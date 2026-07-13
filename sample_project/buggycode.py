import os

password = "admin123"   # Hardcoded secret

def calculate(numbers):
    sum = 0               # Shadows built-in function
    for i in range(len(numbers)):
        sum += numbers[i]

    if len(numbers) == 0:
        print("Empty list")

    return sum / len(numbers)   # Division by zero possible


def login(username, password):
    if username == "admin" and password == "admin":
        print("Login Success")
    else:
        pass


def unused_function():
    x = 10
    y = 20
    z = x + y


print(calculate([]))

os.system("dir")    # Security issue