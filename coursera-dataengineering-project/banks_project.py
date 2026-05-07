#importing necessary libraries
import pandas as pd
import requests
from bs4 import BeautifulSoup
from datetime import datetime
import io
import sqlite3
import lxml


'''
=====Function Definitions=====
'''

def log_progress(message, logfile = "code_log.txt") -> None:
    '''
    Input: message (str), logfile (str, optional)
    Output: None
        This function logs the progress of the code execution by appending a timestamped message to a log file.
        Returns nothing.
    '''
    now = datetime.now()
    timestamp = now.strftime("%Y-%m-%d %H:%M:%S")
    with open(logfile, mode = "a") as f:
        f.write(timestamp + ":" + message + "\n")
        print(f"{timestamp}: {message}")

def extract(url: str, table_attribs = None) -> pd.DataFrame:
    '''
    Input: url (str), table_attribs (list, optional)
    Output: pandas.DataFrame
        This function aims to extract the required
        information from the website and save it to a data frame. The
        function returns the data frame for further processing. '''

    #request information from the website
    r = requests.get(url=url)
    html = r.text
    soup = BeautifulSoup(html,'lxml')
    html_table = soup.find_all('table')[0] #finding the largest banks table
    html_list = pd.read_html(io.StringIO(str(html_table)))[0] #converting the BeautifulSoup object to a list
    df = pd.DataFrame(html_list) #creating a dataframe from html_list
    df.rename(columns = {"Market cap (US$ billion)":"MC_USD_Billion"}, inplace=True)
    log_progress("Data extraction successful.")
    print(df)
    return df
def transform(df, csv_path) -> pd.DataFrame:
    ''' 
    Input: df (pandas.DataFrame), csv_path (str)
    Output: pandas.DataFrame
        This function accesses the CSV file for exchange rate
        information, and adds three columns to the data frame, each
        containing the transformed version of Market Cap column to
        respective currencies'''
    try:
        with open(csv_path, mode="r") as f:
            exchange_rate_text = f.read()
    except Exception as e:
        print("Verify if path to exchange rate CSV file is correct.")
        log_progress(f"Error reading exchange rate CSV file: {e}")
        return df
    rows = exchange_rate_text.strip().replace("\r", "").split("\n") #splitting the text into rows and removing any carriage return characters
    df_rows = [row.split(",") for row in rows if row] #splitting each row into columns and creating a list of lists, while also filtering out any empty rows
    header = [head[0] for head in df_rows[1:]] #setting the Currency labels as header
    element = [float(element[1]) for element in df_rows[1:]] #setting the currency multipliers as the row
    exchange_rate_dict = dict(zip(header,element)) #creating a dictionary by zipping the header and element lists together

    df["MC_GBP_Billion"] = df["MC_USD_Billion"] * exchange_rate_dict["GBP"]
    df["MC_EUR_Billion"] = df["MC_USD_Billion"] * exchange_rate_dict["EUR"]
    df["MC_INR_Billion"] = df["MC_USD_Billion"] * exchange_rate_dict["INR"]
    print(f"Market Cap of {df['Bank name'][4]} in GBP: {df['MC_GBP_Billion'][4]}")
    print(f"Market Cap of {df['Bank name'][4]} in EUR: {df['MC_EUR_Billion'][4]}")
    print(f"Market Cap of {df['Bank name'][4]} in INR: {df['MC_INR_Billion'][4]}")
    log_progress("Data transformation successful.")
    print(df)
    return df


def load_to_csv(df, output_path) -> None:
    ''' 
    Input: df (pandas.DataFrame), output_path (str)
    Output: None
        This function saves the final data frame as a CSV file in
        the provided path. Function returns nothing.'''
    df.to_csv(output_path, index=False)
    log_progress("Data successfully loaded to file.")

# Creating and Connecting to SQLite Database
def load_to_db(df, sql_connection, table_name) -> None:
    ''' 
    Input: df (pandas.DataFrame), sql_connection (sqlite3.Connection), table_name (str)
    Output: None
        This function saves the final data frame to a database
        table with the provided name. Function returns nothing.'''
    try:
        df.to_sql(name=table_name, con=sql_connection, if_exists="replace", index=False)
        sql_connection.commit()
        log_progress("Data successfully loaded to database.")
    except Exception as e:
        if "already exists" in str(e):
            log_progress(f"Table '{table_name}' already exists. Data loading skipped.")
        else:
            print(f"Error occurred while loading data to database: {e}")

def run_query(query_statement, sql_connection):
    ''' This function runs the query on the database table and
    prints the output on the terminal. Function returns nothing. '''
    cur = sql_connection.cursor()
    try:
        res = cur.execute(query_statement)
    except Exception as e:
        print(f"Error occurred while running the query: {e}")
    print(res.fetchall())
    log_progress("Query executed successfully.")


'''
=====Function Calls=====
'''
#defining source URL and CSV path
url_largest_banks = "https://web.archive.org/web/20230908091635/https://en.wikipedia.org/wiki/List_of_largest_banks"
exchange_rate_csv_path = "exchange_rate.csv"

#extracts the table from the URL and transforms the data
df = extract(url_largest_banks)
df_transformed = transform(df, "exchange_rate.csv")

#loads the transformed data to a CSV file
load_to_csv(df_transformed, "largest_banks_transformed.csv")
#defining database path, creating connection, and loading data to database
database_path = "Banks.db"
table_name = 'Largest_banks'
with sqlite3.connect(database_path, timeout=30) as sql_connection: #safe way to connect to the database, as it ensures that the connection is properly closed
    load_to_db(df_transformed, sql_connection, table_name)
    sql_connection.commit() #committing the transaction to save changes to the database
#load_to_db(df_transformed, sql_connection, table_name)
cur = sql_connection.cursor() #creating a cursor object to execute SQL queries
# res = cur.execute("SELECT * FROM largest_banks WHERE MC_USD_Billion > 100")

query_statement1 = "SELECT * FROM Largest_banks"
query_statement2 = "SELECT AVG(MC_GBP_Billion) FROM Largest_banks"
query_statement3 = "SELECT `Bank name` from Largest_banks LIMIT 5"

print(f"Query: \n {query_statement1} \n Output: \n")
run_query(query_statement1, sql_connection)
print(f"Query: \n {query_statement2} \n Output: \n")
run_query(query_statement2, sql_connection)
print(f"Query: \n {query_statement3} \n Output: \n")
run_query(query_statement3, sql_connection)


