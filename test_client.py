#!/usr/bin/env python3
import socket
import time
import sys

def telnet_interact(host, port, commands):
    """Connect to telnet server and send commands."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.connect((host, port))

    response = b""
    while True:
        try:
            chunk = sock.recv(1024)
            if not chunk:
                break
            response += chunk
            if b"Choice:" in response or b"choice:" in response.lower():
                break
        except socket.timeout:
            break
        except:
            break

    print("--- Server Response ---")
    print(response.decode("utf-8", errors="replace"))
    print("--- End Response ---\n")

    for cmd in commands:
        print(f"Sending: {cmd}")
        sock.send((cmd + "\r\n").encode())
        time.sleep(0.5)

        response = b""
        while True:
            try:
                chunk = sock.recv(4096)
                if not chunk:
                    break
                response += chunk
                if b"Choice:" in response or b"choice:" in response.lower() or len(response) > 500:
                    break
            except socket.timeout:
                break
            except:
                break

        print("--- Response ---")
        print(response.decode("utf-8", errors="replace"))
        print()

    sock.close()

if __name__ == "__main__":
    print("=== BBS Telnet Test ===\n")

    # Test 1: Login
    print("\n[TEST 1] Login Flow")
    telnet_interact("127.0.0.1", 4444, ["1", "testuser", "testpass"])

    # Test 2: Register
    print("\n[TEST 2] Register and Login")
    telnet_interact("127.0.0.1", 4444, ["2", "newuser", "password123", "1", "newuser", "password123", "1"])
