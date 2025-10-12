#!/usr/bin/env python3
import pytest
from unittest.mock import Mock, patch
import image_upload

def test_normalize_url_https():
    assert image_upload.normalize_url("http://example.com/image.jpg") == "https://example.com/image.jpg"
    assert image_upload.normalize_url("https://example.com/image.jpg") == "https://example.com/image.jpg"

def test_normalize_url_markdown():
    assert image_upload.normalize_url("[Image](https://example.com/img.jpg)") == "https://example.com/img.jpg"
    assert image_upload.normalize_url("[Test](http://example.com/img.jpg)") == "https://example.com/img.jpg"

def test_normalize_url_strip():
    assert image_upload.normalize_url("  https://example.com/img.jpg  ") == "https://example.com/img.jpg"
    assert image_upload.normalize_url("'https://example.com/img.jpg'") == "https://example.com/img.jpg"
    assert image_upload.normalize_url('"https://example.com/img.jpg"') == "https://example.com/img.jpg"

def test_normalize_url_empty():
    assert image_upload.normalize_url("") == ""
    assert image_upload.normalize_url(None) == ""

@patch('image_upload.requests.head')
@patch('image_upload.requests.get')
def test_is_image_url_ok_valid(mock_get, mock_head):
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.headers = {
        "Content-Type": "image/jpeg",
        "Content-Length": str(50 * 1024)
    }
    mock_head.return_value = mock_response
    
    assert image_upload.is_image_url_ok("https://example.com/image.jpg") == True

@patch('image_upload.requests.head')
def test_is_image_url_ok_not_https(mock_head):
    assert image_upload.is_image_url_ok("http://example.com/image.jpg") == False

@patch('image_upload.requests.head')
def test_is_image_url_ok_wrong_extension(mock_head):
    assert image_upload.is_image_url_ok("https://example.com/file.txt") == False

@patch('image_upload.requests.head')
@patch('image_upload.requests.get')
def test_is_image_url_ok_too_small(mock_get, mock_head):
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.headers = {
        "Content-Type": "image/jpeg",
        "Content-Length": "1024"
    }
    mock_head.return_value = mock_response
    
    assert image_upload.is_image_url_ok("https://example.com/image.jpg") == False

@patch('image_upload.requests.head')
@patch('image_upload.requests.get')
def test_is_image_url_ok_too_large(mock_get, mock_head):
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.headers = {
        "Content-Type": "image/jpeg",
        "Content-Length": str(15 * 1024 * 1024)
    }
    mock_head.return_value = mock_response
    
    assert image_upload.is_image_url_ok("https://example.com/image.jpg") == False

@patch('image_upload.is_image_url_ok')
def test_collect_row_urls(mock_validator):
    mock_validator.return_value = True
    
    row_cells = [
        "https://example.com/1.jpg",
        "https://example.com/2.jpg",
        "https://example.com/3.jpg",
        "https://example.com/4.jpg",
        "https://example.com/5.jpg",
    ]
    
    urls = image_upload.collect_row_urls(row_cells, max_count=5)
    assert len(urls) == 5
    assert urls[0] == "https://example.com/1.jpg"
    assert urls[4] == "https://example.com/5.jpg"

@patch('image_upload.is_image_url_ok')
def test_collect_row_urls_max_count(mock_validator):
    mock_validator.return_value = True
    
    row_cells = [
        "https://example.com/1.jpg",
        "https://example.com/2.jpg",
        "https://example.com/3.jpg",
        "https://example.com/4.jpg",
        "https://example.com/5.jpg",
        "https://example.com/6.jpg",
    ]
    
    urls = image_upload.collect_row_urls(row_cells, max_count=5)
    assert len(urls) == 5

@patch('image_upload.is_image_url_ok')
def test_collect_row_urls_with_invalid(mock_validator):
    def validator_side_effect(url):
        return "valid" in url and "invalid" not in url
    
    mock_validator.side_effect = validator_side_effect
    
    row_cells = [
        "https://example.com/valid1.jpg",
        "https://example.com/invalid.jpg",
        "https://example.com/valid2.jpg",
        "https://example.com/valid3.jpg",
    ]
    
    urls = image_upload.collect_row_urls(row_cells, max_count=5)
    assert len(urls) == 3
    assert all("valid" in url and "invalid" not in url for url in urls)

@patch('image_upload.is_image_url_ok')
def test_collect_row_urls_normalize(mock_validator):
    mock_validator.return_value = True
    
    row_cells = [
        "http://example.com/1.jpg",
        "[Image](https://example.com/2.jpg)",
        "  https://example.com/3.jpg  ",
    ]
    
    urls = image_upload.collect_row_urls(row_cells, max_count=5)
    assert len(urls) == 3
    assert all(url.startswith("https://") for url in urls)
    assert urls[0] == "https://example.com/1.jpg"
    assert urls[1] == "https://example.com/2.jpg"
    assert urls[2] == "https://example.com/3.jpg"

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
