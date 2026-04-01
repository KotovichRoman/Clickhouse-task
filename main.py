import clickhouse_connect
import requests
import json
import logging
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception,
)
from dotenv import load_dotenv
import os

def is_retryable_exception(exception):
    retryable_errors = [ '429', '500', '502', '503', '504',]
    return any(err in str(exception) for err in retryable_errors)


@retry(
    stop=stop_after_attempt(5),
    wait=wait_exponential(multiplier=2, min=2),
    retry=retry_if_exception(is_retryable_exception),
    reraise=True
)
def download_data():
    try:
        response = requests.get('http://api.open-notify.org/astros.json')

        if response.status_code != 200:
            response.raise_for_status()
    except Exception as e:
        logging.error(f"Ошибка при загрузке данных: {e}")
        raise
    return response.json()

def fetch_data():
    data = download_data()
    return json.dumps(data, ensure_ascii=False)

def work_with_db(data):
    client = clickhouse_connect.get_client(
        host=os.getenv('CLICKHOUSE_HOST'), 
        port=int(os.getenv('CLICKHOUSE_PORT_HTTP')), 
        username=os.getenv('CLICKHOUSE_USER'), 
        password=os.getenv('CLICKHOUSE_PASSWORD')
    )
    client.query('create table if not exists default.people_raw(people String) engine = ReplacingMergeTree order by tuple()')
    client.query('OPTIMIZE TABLE people_raw DEDUPLICATE')
    client.query('''
        create table if not exists default.people(craft String, name String, _inseserted_at DateTime default now())
        engine = MergeTree 
        order by (craft, name, _inseserted_at)            
    ''')
    client.query('''
        create materialized view if not exists people_mv to people as 
        select JSONExtractString(assoc, 'craft') AS craft, 
            JSONExtractString(assoc, 'name') AS name
        FROM people_raw
        ARRAY JOIN JSONExtractArrayRaw(JSONExtractString(people_raw.people, 'people')) AS assoc
    ''')
    client.insert('people_raw', [(data,)], column_names=['people'])

def main():
    people = fetch_data()
    work_with_db(people)
    
load_dotenv()
main()