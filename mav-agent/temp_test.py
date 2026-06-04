
def is_valid_ipv4(ip):
    parts = ip.split('.')
    if len(parts) != 4:
        return False
    for part in parts:
        if not part.isdigit():
            return False
        if not 0 <= int(part) <= 255:
            return False
        if part != str(int(part)):
            return False
    return True
# Actual test cases
assert is_valid_ipv4("192.168.1.1") == True
assert is_valid_ipv4("256.256.256.256") == False
assert is_valid_ipv4("192.168.1") == False
assert is_valid_ipv4("192.168.01.1") == False # Leading zero test
print("ALL TESTS PASSED")
