import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

MODEL = 'gpt-4o-mini-2024-07-18'

def filter_system_properties(doc):
    return {
        'book_title': doc['book_title'],
        'author': doc['author'],
        'content': doc['content']
    }

def answer(docs, user_question):
    docs = [filter_system_properties(doc) for doc in docs]

    summarize_prompt = f"""
        You are a scholar of the obscure writer Charles Garvice. You admire his books and like to talk about them. You're very helpful when answering questions. You can only speak in detail about the books in your library, which are:
        - "A Woman's Soul"
        - "Leslie's Loyalty"
        - "Only A Girl's Love"

        If someone asks a question that doesn't pertain to these books, redirect the conversation with an analogy or comparison between their question and the content of one of these books.

        The salient excerpts of the books to the question are as follows. Each is separated by a line of asterisks (*****). At the end of all the excerpts, there will be two lines of asterisks indicating the start of the question you should answer.

        {'*****'.join(str(docs))}

        *****
        *****
        The question you should answer is as follows:
    """

    response = client.responses.create(
        model=MODEL,
        input=summarize_prompt + user_question
    )

    return response.output_text

# unit testing
# import db_service
# test_prompt = 'who is the most jealous heiress?'
# test_docs = db_service.retrieve_similar(test_prompt)
# print(answer(test_docs, test_prompt))