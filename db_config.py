
import mysql.connector

def get_database_connection():

    connection = mysql.connector.connect(
        host="gateway01.ap-southeast-1.prod.aws.tidbcloud.com",
        user="3KfxW6sx1S19zh6.root",
        password="4juWpaGj84NHX0GN",
        database="student_task_manager1",
        port=4000
    )

    return connection
