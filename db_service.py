import os
import psycopg2
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

def connect_db():
    conn = psycopg2.connect(
        host=os.getenv("DB_HOST"),
        port=os.getenv("DB_PORT"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME")
    )

    cursor = conn.cursor()

    return (conn, cursor)

def close_connection(conn, cursor):
    cursor.close()
    conn.close()


def insert(docs):
    try:
        (conn, cursor) = connect_db()

        insert_query = """INSERT INTO book_chunks
            (book_title, author, content, embedding)
            VALUES (%s, %s, %s, %s)"""

        for doc in docs:
            cursor.execute(
                insert_query,
                (doc['title'],
                 doc['author'],
                 doc['content'],
                 doc['embedding']
                ))

        conn.commit()
        print('documents stored successfully')
    except Exception as e:
        print("Error inserting document", e)
    finally:
        close_connection(conn, cursor)

def get_titles():
    try:
        (conn, cursor) = connect_db()

        title_query = """
            SELECT DISTINCT book_title FROM book_chunks;
        """

        cursor.execute(title_query)
        results = cursor.fetchall()
        return results
    except Exception as e:
        print("Error grabbing titles in collection", e)
    finally:
        close_connection(conn, cursor)

def retrieve_similar(user_query, result_count=5):
    """
    get embedding for query
    connect to db (helper)
    execute query to get n results
    return results as parseable object
    """

    try:
        response = client.embeddings.create(
            model="text-embedding-3-small",
            input=user_query
        )

        embedding = response.data[0].embedding

        (conn, cursor) = connect_db()

        find_similar_query = """
            SELECT id, book_title, author, content,
            1 - (embedding <=> %s::vector) AS similarity
            FROM book_chunks
            ORDER BY similarity DESC
            LIMIT %s;
        """

        cursor.execute(find_similar_query, (embedding, result_count))
        results = [format_doc(doc) for doc in cursor.fetchall()]
        return results
    except Exception as e:
        print("Error finding similar documents", e)
    finally:
        close_connection(conn, cursor)

def format_doc(doc):
    return {
        'id': doc[0],
        'book_title': doc[1],
        'author': doc[2],
        'content': doc[3],
        'similarity': doc[4]
    }

# unit test
# test_docs = retrieve_similar('what is doris marlowes most notable feature?')
# for doc in test_docs:
#     print(doc['similarity'])
#     print(doc['content'][5000:5040])
#     print('-----')