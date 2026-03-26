#!/usr/bin/env python3
"""
NICE Project - Main Application
"""

from utils import greet, add, multiply

def main():
    print("Welcome to NICE Project!")
    print("This is your first Python project with Git!")
    print()
    print(greet("Developer"))
    print(f"2 + 3 = {add(2, 3)}")
    print(f"4 * 5 = {multiply(4, 5)}")

if __name__ == "__main__":
    main()
