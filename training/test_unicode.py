#!/usr/bin/env python3
"""
🧪 Unicode Test Script
Tests if emoji and Unicode characters work correctly
"""

# Fix Windows Unicode console issues (same as in main script)
import os
import sys
if sys.platform.startswith('win'):
    try:
        os.system('chcp 65001 >nul 2>&1')
        os.environ['PYTHONIOENCODING'] = 'utf-8'
        if hasattr(sys.stdout, 'reconfigure'):
            sys.stdout.reconfigure(encoding='utf-8', errors='replace')
            sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    except:
        pass

import json
from pathlib import Path

def test_console_output():
    """Test if emojis can be printed to console"""
    print("🧪 Testing console emoji output...")
    
    # Test common emojis used in the training script
    emojis_to_test = [
        "🚀 Rocket (main emoji)",
        "✅ Check mark",
        "❌ Cross mark", 
        "📊 Chart",
        "💾 Disk",
        "🏆 Trophy",
        "📈 Trending up",
        "⏰ Clock",
        "🎯 Target",
        "⚠️ Warning",
        "🧠 Brain",
        "📄 Document"
    ]
    
    print("\nEmoji test results:")
    for emoji_text in emojis_to_test:
        try:
            print(f"  {emoji_text}")
        except UnicodeEncodeError as e:
            print(f"  ERROR: Could not print '{emoji_text}' - {e}")
    
    print("\n✅ Console emoji test completed!")

def test_file_output():
    """Test if emojis can be written to files"""
    print("\n📁 Testing file emoji output...")
    
    test_dir = Path("./unicode_test")
    test_dir.mkdir(exist_ok=True)
    
    # Test JSON file with emojis (like training stats)
    test_data = {
        "title": "🚀 Spacecraft AI Training Test",
        "status": "✅ Success",
        "emojis": ["🚀", "✅", "❌", "📊", "💾", "🏆", "📈", "⏰", "🎯", "⚠️", "🧠", "📄"]
    }
    
    json_file = test_dir / "emoji_test.json"
    try:
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(test_data, f, indent=2, ensure_ascii=False)
        print(f"✅ JSON file with emojis saved: {json_file}")
    except Exception as e:
        print(f"❌ JSON file error: {e}")
    
    # Test markdown file with emojis (like training summary)
    md_file = test_dir / "emoji_test.md"
    try:
        with open(md_file, 'w', encoding='utf-8') as f:
            f.write("# 🚀 Spacecraft AI Training Test\n\n")
            f.write("## Results\n")
            f.write("- ✅ Console output: Working\n")
            f.write("- 💾 File output: Working\n")
            f.write("- 📊 JSON encoding: Working\n")
            f.write("- 🎯 All systems: Operational\n")
        print(f"✅ Markdown file with emojis saved: {md_file}")
    except Exception as e:
        print(f"❌ Markdown file error: {e}")
    
    print(f"\n📁 Test files created in: {test_dir.absolute()}")

def main():
    """Run all Unicode tests"""
    print("🧪" + "="*50)
    print("    UNICODE EMOJI TEST SUITE")  
    print("="*52)
    print(f"Platform: {sys.platform}")
    print(f"Python: {sys.version}")
    print(f"Encoding: {sys.stdout.encoding}")
    print("="*52)
    
    # Test console output
    test_console_output()
    
    # Test file output  
    test_file_output()
    
    print("\n" + "="*52)
    print("🎉 All Unicode tests completed!")
    print("If you can see all emojis above, the fix is working!")
    print("="*52)

if __name__ == "__main__":
    main()
