import os
from openai import OpenAI
from pydantic import BaseModel
from typing import Optional
from dotenv import load_dotenv

import db_service as db
import answer
import text_service
from arize.otel import register

load_dotenv()

tracer_provider = register(
    space_id = "U3BhY2U6MjgzOTg6OU5PcA==",
    api_key = os.getenv("ARIZE_API_KEY"),
    project_name = "garvice"
)

from openinference.instrumentation.openai import OpenAIInstrumentor
OpenAIInstrumentor().instrument(tracer_provider=tracer_provider)

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

MODEL = 'gpt-4o-mini-2024-07-18'

class Category(BaseModel):
    category: str
    books: Optional[list[str]]
    term: Optional[str]

VALID_BOOKS = db.get_titles()

def categorize(input):
    categorize_prompt = """
        Categorize the following input into one of three following categories:
            - "general_lookup"
            - "term_lookup"
            - "unrelated"
            - "book_not_in_collection"
        Your response should be structured as a JSON document.
        Include the "books" and "term" properties only if the category is "term_lookup".

        ###EXAMPLES:

        User: "What role does Doris play in A Woman's Soul?"
        Response: {
                "category": "general_lookup"
            }

        User: "Is there a tennis match in Only A Girl's Love?"
        Response: {
                "category": "term_lookup",
                "books": ["Only A Girl's Love"],
                "term": "tennis"
            }

        User: "aslkfdjs;lakf"
        Response: {
                "category": "unrelated"
            }

        User: "What's the name of Spongebob's best friend?"
        Response: {
                "category": "unrelated"
            }

        ### END EXAMPLES
    """

    categorize_prompt += f"""
        Your library has only the following books:
        {VALID_BOOKS}
        If you would categorize a query as "term_lookup",
        but the book isn't in your library, instead categorize
        that query as "book_not_in_collection". Keep in mind
        that the query might misspell the book they want - if it's
        close to a book in your library, correct their spelling to that book
        and categorize it as "term_lookup".
        """

    response = client.responses.parse(
        model=MODEL,
        input=[
            {"role": "system", "content": categorize_prompt},
            {
                "role": "user",
                "content": input,
            },
        ],
        text_format=Category,
    )

    return response.output_parsed


def run(input):

    """
    take user input
    classify intent via llm completion
        - general lookup
        - unrelated
        - term lookup (return term being looked up and text or list of texts being checked)
    route based on completion:
        - general lookup: retrieve_similar
        - unrelated: boilerplate answer
        - term lookup
            - invoke term lookup method and get 1+ chunks around the term
            - use this to fabricate response
    """

    category = categorize(input)

    match category.category:
        case "general_lookup":
            pass
        case "term_lookup":
            book = text_service.get_book_by_title(category.books[0])
            term_context = text_service.find_word_with_context(book, category.term)
            if term_context:
                return f"yes, {category.term} appears in {category.books[0]}"
            else:
                return f"no, {category.term} doesn't appear in {category.books[0]}"
        case "unrelated":
            pass
        case "book_not_in_collection":
            pass
        case _:
            pass

    # workflow below is basic solution
    relevant_docs= db.retrieve_similar(input)
    return answer.answer(relevant_docs, input)

# unit testing
# print(run('Do they play tennis in Onllly A Girls Love?'))

test_input = input("Ask the bot a question: ")
raise Error('test error')
test_result = run(test_input)
print(test_result)