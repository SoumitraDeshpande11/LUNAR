#!/usr/bin/env python3
"""
🛠️ Unicode Console Fix for Windows
Fixes Unicode encoding issues when running Python scripts with emojis on Windows
"""

import sys
import os
import locale

def fix_windows_unicode():
    """
    Fix Unicode console encoding issues on Windows
    """
    if sys.platform.startswith('win'):
        try:
            # Try to set console codepage to UTF-8 (Windows 10 version 1903+)
            os.system('chcp 65001 >nul 2>&1')
            
            # Set environment variables for UTF-8
            os.environ['PYTHONIOENCODING'] = 'utf-8'
            
            # Configure stdout/stderr to handle UTF-8
            if hasattr(sys.stdout, 'reconfigure'):
                sys.stdout.reconfigure(encoding='utf-8', errors='replace')
                sys.stderr.reconfigure(encoding='utf-8', errors='replace')
            
            # Set locale to UTF-8 if possible
            try:
                locale.setlocale(locale.LC_ALL, 'en_US.UTF-8')
            except locale.Error:
                try:
                    locale.setlocale(locale.LC_ALL, 'C.UTF-8')
                except locale.Error:
                    pass  # Use system default if UTF-8 locales not available
            
            print("✅ Windows console configured for UTF-8")
            return True
            
        except Exception as e:
            print(f"⚠️ Could not fully configure UTF-8 console: {e}")
            print("💡 Tip: Run 'chcp 65001' in your command prompt before running the script")
            return False
    else:
        print("ℹ️ Not running on Windows, no console fix needed")
        return True

def safe_print(*args, **kwargs):
    """
    Safe print function that handles Unicode encoding issues
    """
    try:
        print(*args, **kwargs)
    except UnicodeEncodeError:
        # Fallback: replace problematic characters
        safe_args = []
        for arg in args:
            if isinstance(arg, str):
                # Replace common emoji with safe alternatives
                safe_arg = str(arg).encode('ascii', errors='ignore').decode('ascii')
                safe_args.append(safe_arg)
            else:
                safe_args.append(arg)
        print(*safe_args, **kwargs)

if __name__ == "__main__":
    print("🛠️ Unicode Console Fix Utility")
    print("=" * 50)
    
    success = fix_windows_unicode()
    
    if success:
        print("\n✅ Console configuration complete!")
        print("You can now run your training script with:")
        print("python train_spacecraft_ai.py")
    else:
        print("\n⚠️ Console configuration had issues.")
        print("Try running this command first in your PowerShell/CMD:")
        print("chcp 65001")
        print("set PYTHONIOENCODING=utf-8")
        print("Then run: python train_spacecraft_ai.py")
