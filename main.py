#!/usr/bin/env python3
"""
CloudMind - Personal Cloud Storage dengan AI Assistant via Telegram

Entry point untuk menjalankan sistem CloudMind.
"""

import sys
import os
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

def check_prerequisites():
    """Check required files and environment"""
    print("🔍 Checking prerequisites...")
    
    # Check .env file
    env_file = Path(__file__).parent / ".env"
    if not env_file.exists():
        print("❌ File .env tidak ditemukan.")
        print("   Copy .env.example ke .env dan isi token.")
        return False
    
    # Check Python version
    if sys.version_info < (3, 9):
        print(f"❌ Python {sys.version} kurang dari 3.9")
        return False
    
    print("✅ Prerequisites OK")
    return True

def install_dependencies():
    """Install required packages"""
    print("📦 Installing dependencies...")
    os.system(f"{sys.executable} -m pip install -r requirements.txt")
    print("✅ Dependencies installed")

def run_bot():
    """Start Telegram bot"""
    print("🤖 Starting CloudMind Bot...")
    from bot.main import main as bot_main
    bot_main()

def run_tests():
    """Run basic system tests"""
    print("🧪 Running system tests...")
    
    try:
        from ai.kiro_client import KiroAI
        ai = KiroAI()
        print("✅ AI client initialized")
        
        test_response = ai.chat("Test ping dari CloudMind", max_tokens=50)
        print(f"🤖 AI Test Response: {test_response[:100]}...")
        
    except Exception as e:
        print(f"⚠️  AI test failed: {e}")
    
    print("✅ System tests complete")

def main():
    """Main entry point"""
    print("\n" + "="*50)
    print("CloudMind - Personal Cloud Storage")
    print("AI Assistant via Telegram")
    print("="*50 + "\n")
    
    if not check_prerequisites():
        sys.exit(1)
    
    # Ask for action
    print("\nPilih mode:")
    print("1. Install dependencies")
    print("2. Run bot")
    print("3. Test system")
    print("4. Full setup & run")
    
    choice = input("\nPilihan (1-4): ").strip()
    
    if choice == "1":
        install_dependencies()
    elif choice == "2":
        run_bot()
    elif choice == "3":
        run_tests()
    elif choice == "4":
        install_dependencies()
        run_tests()
        run_bot()
    else:
        print("Pilihan tidak valid. Exiting.")

if __name__ == "__main__":
    main()
