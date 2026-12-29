import sys
import os
from smolagents import tool

# Ensure current directory is in path
sys.path.insert(0, os.path.dirname(__file__))

from gh_tool import gh_tool

def test_gh_tool():
    print("Testing gh_tool...")
    res = gh_tool(query="smolagents-test")
    print(f"Result: {res}")
    assert "smolagents-test" in res
    print("TEST PASSED SUCCESSFULLY.")

if __name__ == '__main__':
    test_gh_tool()
