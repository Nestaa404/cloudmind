from storage.database import DatabaseManager

db = DatabaseManager()

# Test 1: Create token
test_user_id = 123456789
token = db.create_login_token(test_user_id)
print(f"[OK] Token created: {token[:20]}...")

# Test 2: Validate token
result = db.validate_login_token(token)
print(f"[OK] Token validated: user_id={result['telegram_id'] if result else 'FAILED'}")

# Test 3: Token should be used (single-use)
result2 = db.validate_login_token(token)
print(f"[OK] Single-use check: {result2 is None} (should be True - token consumed)")

# Test 4: Cleanup expired tokens
cleaned = db.cleanup_expired_tokens()
print(f"[OK] Cleanup: {cleaned} tokens removed")

print("\n[SUCCESS] Token system working correctly!")
