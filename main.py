import requests
import json
import random


def get_users():
    random_number = random.randint(0, 500000)

    response = requests.get(
        f"https://api.github.com/users?since={random_number}&per_page=100",
        timeout=10
    )

    response.raise_for_status()
    return response.json()


def extract_usernames(users):
    usernames = []

    for i in range(0, len(users)):
        if users[i]["type"] == "User":
            usernames.append(users[i]["login"])
            print(users[i]["login"])

    return usernames


def save_users(usernames):
    with open("users.json", "w") as file:
        json.dump(usernames, file, indent=4)


def main():
    users = get_users()
    usernames = extract_usernames(users)
    save_users(usernames)

    print(usernames)
    print(len(usernames))


try:
    main()

except Exception as e:
    print(f"Error message: {e}")
    print(f"Error type: {type(e).__name__}")
