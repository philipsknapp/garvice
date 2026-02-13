'''
read all files in the books folder.
for each file:
    - V summarize the full book (actually, maybe that isn't going to work - or I'd need to use a different model)
    - get metadata set (title and author for now.)
    - create chunks
        - break into fixed-size chunks (token first, then split around groups of tokens, then back to text?)
            - text-embedding-3-small can handle 8191 tokens/request
        - add metadata (name of the author, name of the book, number of chunks, index of the chunk) to each chunk
        - add summary to beginning of each chunk
    - generate embedding
    - add to database with some metadata as column values

from here, can test initial retrievals
'''

import os
import re
import math
from openai import OpenAI
from dotenv import load_dotenv
import db_service

load_dotenv()

EMBEDDING_MODEL = 'text-embedding-3-small'
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

def process_dataset():
    texts = get_book_texts()
    for text in texts:
        summary = summarize(text)
        metadata = get_metadata(text)
        chunks = chunk(text)
        final_chunks = [augment(chunk, summary, metadata) for chunk in chunks]

        final_chunks = embed_batch(final_chunks)
        final_chunks = apply_metadata(final_chunks, metadata)
        db_service.insert(final_chunks)

def get_book_texts(directory='books'):
    result = []
    files = [file for file in os.listdir(directory) if file.endswith('.txt')]
    print(files)

    for file in files:
        full_path = os.path.join(directory, file)
        open_file = open(full_path, 'r')
        result.append(open_file.read())

    return result


def summarize(text):
    summarize_prompt = """
        Write a short (250 word or less) summary of the text.
        Focus on plot and characters.
    """

    response = client.responses.create(
        model='gpt-5-mini', # large context window needed
        input=summarize_prompt + text
    )

    return response.output_text

def get_metadata(text):
    title_match = re.search(r'Title: (.+?)\n', text)
    if title_match:
        title = title_match.group(1).title()
        print(title)
    else:
        title = "Not Found"

    author_match = re.search(r'Author: (.+?)\n', text)
    if author_match:
        author = author_match.group(1).title()
        print(author)
    else:
        author = "Not Found"

    return { 'title': title, 'author': author }


def augment(text, summary, metadata):
    return ("Significant Metadata For This Text:\n" + str(metadata) + "\n\n" +
            "Summary Of The Book This Text Belongs To:\n" + summary + "\n\n" +
            text
           )

def chunk(text, chunk_size=6_000):
    chunks = []

    overlap = math.floor(chunk_size * .02)
    for idx in range(0, len(text), chunk_size - overlap):
        chunks.append(text[idx:idx + chunk_size])

    return chunks

def embed_batch(chunks, batch_size=100):
    """
    return list of chunk objects with content and embedding properties
    """
    embedding_list = []

    (conn, cursor) = db_service.connect_db()
    try:
        for i in range(0, len(chunks), batch_size):
            batch = chunks[i:i + batch_size]

            response = client.embeddings.create(
                model=EMBEDDING_MODEL,
                input=batch
            )

            embeddings = [item.embedding for item in response.data]
            embedding_list = embedding_list + embeddings

        result = [{'content': chunks[idx], 'embedding': embedding_list[idx]}
                  for idx in range(len(chunks))]
        return result
    except Exception as e:
        pass
    finally:
        db_service.close_connection(conn, cursor)

def apply_metadata(chunks, metadata):
    for chunk in chunks:
        chunk['author'] = metadata['author']
        chunk['title'] = metadata['title']

    return chunks


process_dataset()

# unit testing
# test_text = get_book_texts()[0]
# test_meta = get_metadata(test_text)
# test_chunks = chunk(test_text[0:40_000])
# embedded = embed_batch(test_chunks, batch_size=100)
# embedded = apply_metadata(embedded, test_meta)
# for obj in embedded:
#     print(obj['title'])
#     print(obj['author'])
#     print(obj['content'][0:10])
#     print(len(obj['embedding']))
#     print(obj['embedding'][0:10])
#     print('---------')