import re
import os

def get_book_by_title(title):
    formatted_title = re.sub(r'\s', '_', title)
    formatted_title = re.sub(r"'", '', formatted_title)
    formatted_title = formatted_title.lower()

    filename = f"books/{formatted_title}.txt"
    if os.path.isfile(filename):
        return open(filename, 'r').read()
    else:
        return None

def find_word_with_context(text, term, window=100):
    pattern = (rf'(?i){term}')
    result = re.search(pattern, text)
    if result:
        match_idx = result.start()
        print("match index: ", match_idx)
        return text[max(match_idx - window, 0): min(match_idx + window, len(text))]
    else:
        return None