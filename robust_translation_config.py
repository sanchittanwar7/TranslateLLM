#!/usr/bin/env python3
"""
Configuration and helper script for handling API overload issues
"""

import time
import random
from datetime import datetime, timedelta

class TranslationConfig:
    """Configuration class for robust translation"""
    
    # API Rate limiting settings
    BASE_DELAY = 3.0  # Base delay between requests
    MAX_DELAY = 120.0  # Maximum delay
    JITTER_RANGE = 2.0  # Random jitter to prevent thundering herd
    
    # Retry settings
    MAX_RETRIES = 5
    BACKOFF_MULTIPLIER = 2
    BACKOFF_BASE = 5
    
    # Overload handling
    OVERLOAD_COOLDOWN = 300  # 5 minutes cooldown on repeated 529s
    MAX_CONSECUTIVE_FAILURES = 3
    
    # Chunk processing
    RECOMMENDED_CHUNK_SIZE = 20  # Pages per batch
    CHECKPOINT_INTERVAL = 5  # Save progress every N pages

def get_recommended_schedule():
    """
    Get recommended processing schedule to avoid peak API usage
    """
    current_hour = datetime.now().hour
    
    # API is typically less loaded during these hours (UTC)
    low_traffic_hours = [2, 3, 4, 5, 6, 7, 8, 9, 22, 23]
    medium_traffic_hours = [1, 10, 11, 21]
    high_traffic_hours = [12, 13, 14, 15, 16, 17, 18, 19, 20]
    
    if current_hour in low_traffic_hours:
        return {
            "recommendation": "OPTIMAL",
            "delay": 2.0,
            "chunk_size": 25,
            "message": "Low API traffic period - optimal for translation"
        }
    elif current_hour in medium_traffic_hours:
        return {
            "recommendation": "GOOD", 
            "delay": 4.0,
            "chunk_size": 15,
            "message": "Medium API traffic - good for translation"
        }
    else:
        return {
            "recommendation": "CAUTIOUS",
            "delay": 8.0,
            "chunk_size": 10,
            "message": "High API traffic - use increased delays"
        }

def calculate_adaptive_delay(consecutive_failures: int, base_delay: float = 3.0) -> float:
    """Calculate adaptive delay based on recent failures"""
    if consecutive_failures == 0:
        return base_delay
    elif consecutive_failures <= 2:
        return base_delay * 2
    elif consecutive_failures <= 4:
        return base_delay * 4
    else:
        return min(base_delay * 8, 60.0)  # Cap at 60 seconds

def print_optimization_tips():
    """Print tips for optimizing translation"""
    schedule = get_recommended_schedule()
    
    print("\n" + "="*60)
    print("🚀 TRANSLATION OPTIMIZATION GUIDE")
    print("="*60)
    
    print(f"📊 Current Status: {schedule['recommendation']}")
    print(f"⏰ Current Time: {datetime.now().strftime('%H:%M UTC')}")
    print(f"💡 {schedule['message']}")
    print(f"⚡ Recommended Delay: {schedule['delay']}s")
    print(f"📦 Recommended Chunk Size: {schedule['chunk_size']} pages")
    
    print("\n📋 BEST PRACTICES:")
    print("• Process during low-traffic hours (2-9 AM, 10-11 PM UTC)")
    print("• Use smaller chunks (10-20 pages) during peak hours")
    print("• Increase delays if you encounter 529 errors")
    print("• Monitor logs for consecutive failures")
    print("• Consider processing overnight for large books")
    
    print("\n🛠️ TROUBLESHOOTING 529 ERRORS:")
    print("• Wait 5-10 minutes before retrying")
    print("• Reduce chunk size to 5-10 pages")
    print("• Increase delay to 10-15 seconds")
    print("• Try different times of day")
    print("• Use --delay flag with higher values")
    
    print("\n💰 COST OPTIMIZATION:")
    print("• Process in chunks to monitor costs")
    print("• Test with 5-10 pages first")
    print("• Estimated cost for 250 pages: $15-25")
    
    print("="*60)

# Example usage for different scenarios
SCENARIO_CONFIGS = {
    "low_traffic": {
        "delay": 2.0,
        "chunk_size": 25,
        "description": "Off-peak hours processing"
    },
    "high_traffic": {
        "delay": 8.0, 
        "chunk_size": 10,
        "description": "Peak hours with caution"
    },
    "after_529_errors": {
        "delay": 15.0,
        "chunk_size": 5,
        "description": "Recovery mode after overload errors"
    },
    "test_run": {
        "delay": 5.0,
        "chunk_size": 3,
        "description": "Initial testing"
    }
}

if __name__ == "__main__":
    print_optimization_tips()