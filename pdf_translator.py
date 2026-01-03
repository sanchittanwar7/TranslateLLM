#!/usr/bin/env python3
"""
PDF to Hindi Translation Script
Translates PDF content using Claude API with progress tracking and structured output
"""

import os
import sys
import json
import logging
from datetime import datetime
from pathlib import Path
import PyPDF2
import anthropic
import argparse
from typing import List, Dict, Any
import time
import random
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

class PDFTranslator:
    def __init__(self, api_key: str, output_dir: str = "translation_output"):
        """
        Initialize the PDF Translator
        
        Args:
            api_key: Claude API key
            output_dir: Directory to save output files
        """
        self.client = anthropic.Anthropic(api_key=api_key)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        
        # Setup logging
        self.setup_logging()
        
        # Translation prompt template
        self.translation_prompt = """
You are an expert English to Hindi translator. Please translate the following English text to Hindi while:

1. Maintaining the original meaning and tone
2. Preserving proper nouns (names, places, companies) in their original form
3. Keeping the structure and formatting intact
4. Using natural, fluent Hindi that sounds good to native speakers
5. Maintaining any special formatting like headings, bullet points, etc.

Please return the translation in markdown format, preserving the structure.

Text to translate:
{text}

Please provide only the Hindi translation without any additional commentary.
"""

    def setup_logging(self):
        """Setup logging configuration"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Main log file
        log_file = self.output_dir / f"translation_log_{timestamp}.log"
        
        # Raw translation log file
        self.raw_log_file = self.output_dir / f"raw_translations_{timestamp}.log"
        
        # Configure main logger
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file),
                logging.StreamHandler(sys.stdout)
            ]
        )
        self.logger = logging.getLogger(__name__)
        
        # Setup raw translation logger
        self.raw_logger = logging.getLogger('raw_translations')
        self.raw_logger.setLevel(logging.INFO)
        raw_handler = logging.FileHandler(self.raw_log_file)
        raw_handler.setFormatter(logging.Formatter('%(asctime)s - Page %(message)s'))
        self.raw_logger.addHandler(raw_handler)
        self.raw_logger.propagate = False

    def extract_text_from_pdf(self, pdf_path: str, start_page: int, end_page: int) -> List[Dict[str, Any]]:
        """
        Extract text from PDF pages
        
        Args:
            pdf_path: Path to PDF file
            start_page: Starting page number (1-indexed)
            end_page: Ending page number (1-indexed)
            
        Returns:
            List of dictionaries with page number and text content
        """
        self.logger.info(f"Extracting text from PDF: {pdf_path}")
        self.logger.info(f"Pages {start_page} to {end_page}")
        
        pages_data = []
        
        try:
            with open(pdf_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                total_pages = len(pdf_reader.pages)
                
                # Validate page range
                if start_page < 1 or end_page > total_pages:
                    raise ValueError(f"Invalid page range. PDF has {total_pages} pages.")
                
                if start_page > end_page:
                    raise ValueError("Start page must be less than or equal to end page.")
                
                self.logger.info(f"PDF has {total_pages} pages total")
                
                # Extract text from specified pages
                for page_num in range(start_page - 1, end_page):  # Convert to 0-indexed
                    try:
                        page = pdf_reader.pages[page_num]
                        text = page.extract_text()
                        
                        if text.strip():  # Only process pages with content
                            pages_data.append({
                                'page_number': page_num + 1,  # Convert back to 1-indexed
                                'text': text.strip()
                            })
                            self.logger.info(f"Extracted text from page {page_num + 1} ({len(text)} characters)")
                        else:
                            self.logger.warning(f"Page {page_num + 1} appears to be empty or contains only images")
                            
                    except Exception as e:
                        self.logger.error(f"Error extracting text from page {page_num + 1}: {str(e)}")
                        
        except Exception as e:
            self.logger.error(f"Error reading PDF file: {str(e)}")
            raise
            
        self.logger.info(f"Successfully extracted text from {len(pages_data)} pages")
        return pages_data

    @retry(
        stop=stop_after_attempt(5),
        wait=wait_exponential(multiplier=1, min=4, max=60),
        retry=retry_if_exception_type((anthropic.APIError, anthropic.RateLimitError))
    )
    def _make_api_call(self, prompt: str, page_number: int):
        """
        Make API call with retry logic
        """
        self.logger.info(f"Making API call for page {page_number}")
        
        # Add random jitter to prevent thundering herd
        jitter = random.uniform(0.5, 2.0)
        time.sleep(jitter)
        
        response = self.client.messages.create(
            model="claude-3-7-sonnet-latest",
            max_tokens=4000,
            temperature=0.1,
            messages=[{
                "role": "user",
                "content": prompt
            }]
        )
        return response

    def translate_text(self, text: str, page_number: int) -> str:
        """
        Translate text using Claude API with robust error handling
        
        Args:
            text: Text to translate
            page_number: Page number for logging
            
        Returns:
            Translated text in Hindi
        """
        max_retries = 3
        base_delay = 5
        
        for attempt in range(max_retries):
            try:
                self.logger.info(f"Translating page {page_number} ({len(text)} characters) - Attempt {attempt + 1}")
                
                # Prepare the prompt
                prompt = self.translation_prompt.format(text=text)
                
                # Make API call with retry logic
                response = self._make_api_call(prompt, page_number)
                
                translation = response.content[0].text.strip()
                
                # Log raw translation
                self.raw_logger.info(f"{page_number}:\n--- ORIGINAL ---\n{text}\n--- TRANSLATION ---\n{translation}\n{'='*80}")
                
                self.logger.info(f"Successfully translated page {page_number} ({len(translation)} characters)")
                return translation
                
            except anthropic.APIError as e:
                if "overloaded" in str(e).lower() or "529" in str(e):
                    delay = base_delay * (2 ** attempt) + random.uniform(0, 5)
                    self.logger.warning(f"API overloaded for page {page_number}, attempt {attempt + 1}/{max_retries}. Waiting {delay:.1f} seconds...")
                    
                    if attempt < max_retries - 1:
                        time.sleep(delay)
                        continue
                    else:
                        self.logger.error(f"Failed to translate page {page_number} after {max_retries} attempts due to overload")
                        return f"[Translation failed for Page {page_number}: API overloaded after {max_retries} attempts]"
                else:
                    self.logger.error(f"API error for page {page_number}: {str(e)}")
                    return f"[Translation Error for Page {page_number}: {str(e)}]"
                    
            except anthropic.RateLimitError as e:
                delay = base_delay * (2 ** attempt) + random.uniform(0, 10)
                self.logger.warning(f"Rate limit hit for page {page_number}, attempt {attempt + 1}/{max_retries}. Waiting {delay:.1f} seconds...")
                
                if attempt < max_retries - 1:
                    time.sleep(delay)
                    continue
                else:
                    self.logger.error(f"Failed to translate page {page_number} after {max_retries} attempts due to rate limiting")
                    return f"[Translation failed for Page {page_number}: Rate limited after {max_retries} attempts]"
                    
            except Exception as e:
                self.logger.error(f"Unexpected error translating page {page_number}: {str(e)}")
                return f"[Translation Error for Page {page_number}: {str(e)}]"
        
        return f"[Translation failed for Page {page_number}: Maximum retries exceeded]"

    def save_translation(self, translations: List[Dict[str, Any]], original_filename: str) -> str:
        """
        Save translations to markdown file
        
        Args:
            translations: List of translation dictionaries
            original_filename: Original PDF filename
            
        Returns:
            Path to saved file
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_filename = f"{Path(original_filename).stem}_hindi_{timestamp}.md"
        output_path = self.output_dir / output_filename
        
        self.logger.info(f"Saving translations to: {output_path}")
        
        try:
            with open(output_path, 'w', encoding='utf-8') as f:
                # Write header
                f.write(f"# {Path(original_filename).stem} - हिंदी अनुवाद\n\n")
                f.write(f"**मूल फ़ाइल:** {original_filename}\n")
                f.write(f"**अनुवाद दिनांक:** {datetime.now().strftime('%d %B %Y, %H:%M:%S')}\n")
                f.write(f"**कुल पृष्ठ:** {len(translations)}\n\n")
                f.write("---\n\n")
                
                # Write translations
                for translation in translations:
                    f.write(f"## पृष्ठ {translation['page_number']}\n\n")
                    f.write(f"{translation['hindi_text']}\n\n")
                    f.write("---\n\n")
                
                # Write footer
                f.write(f"\n*यह अनुवाद Claude AI द्वारा किया गया है।*\n")
                
            self.logger.info(f"Successfully saved translation to: {output_path}")
            return str(output_path)
            
        except Exception as e:
            self.logger.error(f"Error saving translation: {str(e)}")
            raise

    def translate_pdf(self, pdf_path: str, start_page: int, end_page: int, 
                     delay_between_requests: float = 3.0) -> str:
        """
        Main method to translate PDF
        
        Args:
            pdf_path: Path to PDF file
            start_page: Starting page number (1-indexed)
            end_page: Ending page number (1-indexed)
            delay_between_requests: Delay between API calls in seconds
            
        Returns:
            Path to output file
        """
        start_time = datetime.now()
        self.logger.info(f"Starting PDF translation: {pdf_path}")
        self.logger.info(f"Page range: {start_page} to {end_page}")
        
        try:
            # Extract text from PDF
            pages_data = self.extract_text_from_pdf(pdf_path, start_page, end_page)
            
            if not pages_data:
                raise ValueError("No text found in specified page range")
            
            # Translate each page
            translations = []
            total_pages = len(pages_data)
            
            for i, page_data in enumerate(pages_data, 1):
                self.logger.info(f"Processing page {i}/{total_pages} (PDF page {page_data['page_number']})")
                
                # Translate the text
                hindi_text = self.translate_text(page_data['text'], page_data['page_number'])
                
                translations.append({
                    'page_number': page_data['page_number'],
                    'original_text': page_data['text'],
                    'hindi_text': hindi_text
                })
                
                # Progress update
                progress = (i / total_pages) * 100
                self.logger.info(f"Progress: {progress:.1f}% ({i}/{total_pages})")
                
                # Rate limiting with jitter
                if i < total_pages:  # Don't delay after the last request
                    delay_with_jitter = delay_between_requests + random.uniform(0, 2)
                    self.logger.info(f"Waiting {delay_with_jitter:.1f} seconds before next request...")
                    time.sleep(delay_with_jitter)
            
            # Save translations
            output_path = self.save_translation(translations, pdf_path)
            
            # Final statistics
            end_time = datetime.now()
            duration = end_time - start_time
            
            self.logger.info("="*60)
            self.logger.info("TRANSLATION COMPLETED SUCCESSFULLY")
            self.logger.info(f"Total pages translated: {len(translations)}")
            self.logger.info(f"Total time taken: {duration}")
            self.logger.info(f"Output file: {output_path}")
            self.logger.info(f"Raw translations log: {self.raw_log_file}")
            self.logger.info("="*60)
            
            return output_path
            
        except Exception as e:
            self.logger.error(f"Translation failed: {str(e)}")
            raise


def main():
    """Main function to run the script"""
    parser = argparse.ArgumentParser(description="Translate PDF from English to Hindi using Claude API")
    parser.add_argument("pdf_path", help="Path to the PDF file")
    parser.add_argument("start_page", type=int, help="Start page number (1-indexed)")
    parser.add_argument("end_page", type=int, help="End page number (1-indexed)")
    parser.add_argument("--api-key", required=True, help="Claude API key")
    parser.add_argument("--output-dir", default="translation_output", help="Output directory")
    parser.add_argument("--delay", type=float, default=3.0, help="Delay between API requests (seconds)")
    parser.add_argument("--resume", action="store_true", help="Resume from last successful page")
    
    args = parser.parse_args()
    
    # Validate inputs
    if not os.path.exists(args.pdf_path):
        print(f"Error: PDF file not found: {args.pdf_path}")
        sys.exit(1)
    
    if args.start_page <= 0 or args.end_page <= 0:
        print("Error: Page numbers must be positive integers")
        sys.exit(1)
    
    if args.start_page > args.end_page:
        print("Error: Start page must be less than or equal to end page")
        sys.exit(1)
    
    try:
        # Initialize translator
        translator = PDFTranslator(args.api_key, args.output_dir)
        
        # Run translation
        output_file = translator.translate_pdf(
            args.pdf_path, 
            args.start_page, 
            args.end_page, 
            args.delay
        )
        
        print(f"\nTranslation completed successfully!")
        print(f"Output file: {output_file}")
        
    except Exception as e:
        print(f"Error: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()