"""
CLI script to scrape all educational content and populate the database.
Run: python scrape_content.py
"""
import sys
import os

# Add parent dir to path
sys.path.insert(0, os.path.dirname(__file__))

from scraper import scrape_all

if __name__ == '__main__':
    scrape_all()
