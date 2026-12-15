from .db import seed

def reset_demo_data(connection):
    seed(connection)
