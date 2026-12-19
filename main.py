import requests
import json
import random
import os
from dotenv import load_dotenv

load_dotenv()
token = os.getenv("GITHUB_TOKEN")
if not token:
    raise ValueError("GitHub Token not found!")

headers = {
    "Authorization": f"Bearer {token}",
    "Accept": "application/vnd.github+json"
}


def get_users():
    random_number = random.randint(0, 500000)

    response = requests.get(
        f"https://api.github.com/users?since={random_number}&per_page=100", headers=headers,
        timeout=10
    )

    response.raise_for_status()
    return response.json()


def load_users():
    try:
        with open("users.json", "r") as file:
            return json.load(file)
    except FileNotFoundError:
        print("File was not Found!!")
        return {}


def extract_usernames(users):

    usernames = {}
    for i in range(len(users)):
        if users[i]["type"] == "User":
            usernames[str(users[i]["id"])] = users[i]["login"]

            print(users[i]["login"])
    return usernames


def extract_repos():
    with open("users.json", "r") as file:
        all_repos = load_repos()

        users_load = json.load(file)
        for user_id, username in list(users_load.items())[:11]:
            user_repos = []
            if (user_id in all_repos):
                continue
            print(user_id, username)
            page = 1
            while (True):
                response_repos = requests.get(
                    f"https://api.github.com/users/{username}/repos?per_page=100&page={page}", headers=headers,
                    timeout=10)
                response_repos.raise_for_status()
                repos = response_repos.json()
                print(f"\nRepos: {len(repos)}\nPage: {page}")
                for repo in repos:
                    user_repos.append({
                        "name": repo["name"],
                        "language": repo["language"],
                        "languages_url": repo["languages_url"]
                    })

                if (len(repos) < 100):
                    break
                page += 1
            all_repos[user_id] = {
                "username": username,
                "repositories": user_repos
            }
            save_repos(all_repos)
        return all_repos


def extract_languages():
    repos_load = load_repos()
    total_languages = {}
    for i in list(repos_load)[:3]:
        for j in repos_load[i]["repositories"][:5]:

            response = requests.get(
                j["languages_url"],
                headers=headers,
                timeout=10
            )

            response.raise_for_status()
            languages = response.json()
            print(j["name"])
            print(languages)
            for language, size in languages.items():
                previous_size = total_languages.get(language, 0)
                new_size = previous_size + size
                total_languages[language] = new_size

    print(languages)
    print(total_languages)


def load_repos():
    try:
        with open("repositories.json", "r") as file:
            return json.load(file)
    except FileNotFoundError:
        print("File was not Found!!")
        return {}


def save_repos(all_repos):
    with open("repositories.tmp", "w") as file:
        json.dump(all_repos, file, indent=4)
    os.replace("repositories.tmp", "repositories.json")


def save_users(usernames):
    with open("users.json", "w") as file:
        json.dump(usernames, file, indent=4)


def main():
    old_users = load_users()

    users = get_users()
    new_users = extract_usernames(users)

    old_users.update(new_users)
    save_users(old_users)
    repos = extract_repos()
    extract_languages()

    # print(old_users)
    print(f"Total users: {len(old_users)}")


try:
    main()

except Exception as e:
    print(f"Error message: {e}")
    print(f"Error type: {type(e).__name__}")
