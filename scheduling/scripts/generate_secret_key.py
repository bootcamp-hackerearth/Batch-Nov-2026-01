"""Generate Secret Key for JWT Auth"""

import secrets

print("Generated Secret Key: ")
print(secrets.token_hex(32))