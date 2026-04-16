# -*- coding: utf-8 -*-
"""
Created on Wed Apr  2 18:57:50 2025

@author: rajeev.chahar
"""
import pandas as pd
import mariadb as sql
import json

# Loading database config details
db_config_file = 'D:/BAML/Production/Equity/dev/Invesco_MSCI/Modules/db_config.json'
with open(db_config_file, 'rb') as f: 
    json_data = json.load(f)
    db_config = json_data['DB_CONFIG']


class DatabaseManager:
    """
    A class to manage and execute raw SQL queries using a context manager
    
    Attributes:
        db_config (dict): Database configuration details
        connection (Optional[sql.Connection]): Active database connection
        cursor (Optional[sql.Cursor]): Cursor object for executing SQL query
    """

    def __init__(self):
        self.db_config = db_config
        self.connection = None
        self.cursor = None

    def __enter__(self):
        """
        Enter the runtime context and open a database connection
        This method is called when the execution flow enters the 'with' statement

        Returns:
            DatabaseManager: The current instance for executing queries
        """
        self.connection = sql.connect(**self.db_config)
        self.cursor = self.connection.cursor()
        print("Database connection is successfully established...\n")
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        """
        Exit the runtime context and close the connection and cursor
        This method is called when the execution flow exits the 'with' statement
        
        Parameters:
            exc_type: Exception type
            exc_value: Exception value
            traceback: Traceback object
        """
        if self.cursor:
            self.cursor.close()
        if self.connection:
            self.connection.close()
            print("\n...Database connection is successfully closed")

    
    def fetch_data(self, database, table, columns=['*'], where_clause='1=1'):
        """
        Fetch data from database table based on column names and WHERE clauses
        
        Parameters:
            database (str): Name of the database
            table (str): Name of the table
            columns (list): List of columns to select
            where_clause (str): WHERE clause to conditionally filter the records
        
        Returns:
            data_df (pd.DataFrame) : Dataframe of the requested data
        """
        
        query = f"SELECT {', '.join(columns)} FROM {database}.{table} WHERE {where_clause}"
        
        if not self.connection:
            raise ConnectionError("Error connecting to database")
            
        try:
            print("="*75)
            print(f"Executing query --> {query}\n")
            self.cursor.execute(query)
            data_df = pd.DataFrame(self.cursor.fetchall())
            if len(data_df)>0:
                data_df.columns = [row[0] for row in self.cursor.description]
            for col in data_df.select_dtypes(include=['object']).columns:
                try:
                    data_df[col] = pd.to_datetime(data_df[col])
                except:
                    pass
            print(f"*** {self.cursor.rowcount} records successfully fetched ***")
            print("="*75,"\n")
            return data_df
        
        except Exception as e:
            print(f"SQL Error: {e}")


    def dump_data(self, database, table, columns=['*'], update_type='REPLACE', data_to_upload=None):
        """
        Dump data into a specified table in the database

        Parameters:
            database (str): Name of the database
            table (str): Name of the table
            columns (list): List of columns to update
            insertion_type (str): whether to INSERT or REPLACE the data in the database table
            data_to_upload (pd.DataFrame): data to be uploaded to database
            
        Returns:
            None: Prints "{x} records successfully uploaded to database" on successful execution else raises error
        """
        # Build the SQL query
        placeholders = ", ".join([f"%({col})s" for col in columns])
        column_names = ", ".join(columns)
        query = f"{update_type} INTO {database}.{table} ({column_names}) VALUES ({placeholders})"
        
        if not self.connection:
            raise ConnectionError("Error connecting to database")

        try:
            data_list_of_dict = data_to_upload.to_dict(orient='records')
            print("="*75)
            print(f"Executing query --> {query}\n")
            self.cursor.executemany(query, data_list_of_dict)
            self.connection.commit()
            print(f"*** {len(data_list_of_dict)} records successfully uploaded to {database}.{table} ***")
            print("="*75,"\n")
            
        except Exception as e:
            print(f"SQL Error: {e}")
            

if __name__ == "__main__":
    with DatabaseManager() as db:
        database_name = "swaps"
        table_name = "levels"
        # column_names = ["*"]
        # and_conditions = [('date','>=','2025-04-01'),
        #              ('level','>=',100)
        # ]
        # and_conditions = None
        # or_conditions = [('ticker','=','MLSRSJ2 Index'),
        #                  ('ticker','=','MLSRSJ5 Index')
        # ]
        where_clause = "date BETWEEN '2025-04-01' AND '2025-04-10'"
        data_df = db.fetch_data(database_name, table_name, where_clause=where_clause)


