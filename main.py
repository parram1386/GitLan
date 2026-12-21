import json
import os
import argparse
import random
import csv
import requests
from dotenv import load_dotenv
import matplotlib.pyplot as plt

load_dotenv()
token = os.getenv("GITHUB_TOKEN")
if not token:
    raise ValueError("GitHub Token not found!")

headers = {
    "Authorization": f"Bearer {token}",
    "Accept": "application/vnd.github+json"
}


def arg_parse():
    parser = argparse.ArgumentParser(
        description="Analyze programming language usage across GitHub repositories.")
    parser.add_argument(
        "--users", help="Maximum number of GitHub users to analyze (default: 100)", type=int, default=100)
    parser.add_argument(
        "--repos", help="Maximum number of repositories to analyze per user (default: 20)", type=int, default=20)
    args = parser.parse_args()
    if (args.users <= 0 or args.repos <= 0):
        parser.error("--users and --repos must be positive integers.")
    return args


def api_request(url):
    try:
        return requests.get(url, headers=headers, timeout=10)
    except requests.exceptions.Timeout:
        print("Request timed out!")
        return None
    except requests.exceptions.ConnectionError:
        print("Connection failed!")
        return None


def is_rate_limited(response):
    remaining = response.headers.get("X-RateLimit-Remaining")
    return response.status_code == 429 or (
        response.status_code == 403 and (
            remaining == "0" or
            response.headers.get("Retry-After") is not None or
            "secondary rate limit" in response.text.lower()
        )
    )


def get_users():
    random_number = random.randint(0, 500000)
    response = api_request(
        f"https://api.github.com/users?since={random_number}&per_page=100"
    )
    if response is None:
        raise RuntimeError("Could not fetch users!")
    if is_rate_limited(response):
        raise RuntimeError("Rate Limit Reached!")
    response.raise_for_status()
    return response.json(), response.headers.get("X-RateLimit-Remaining") == "0"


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


def extract_repos(users_limit):
    with open("users.json", "r") as file:
        all_repos = load_repos()
        users_load = json.load(file)
        for user_id, username in list(users_load.items())[:users_limit]:
            user_repos = []
            if user_id in all_repos:
                continue
            print(user_id, username)
            page = 1
            while True:
                response_repos = api_request(
                    f"https://api.github.com/users/{username}/repos?per_page=100&page={page}"
                )
                if response_repos is None:
                    raise RuntimeError("Could not fetch repositories!")
                if is_rate_limited(response_repos):
                    raise RuntimeError("Rate Limit Reached!")
                response_repos.raise_for_status()
                repos = response_repos.json()
                print(f"\nRepos: {len(repos)}\nPage: {page}")
                for repo in repos:
                    user_repos.append({
                        "name": repo["name"],
                        "language": repo["language"],
                        "languages_url": repo["languages_url"]
                    })
                exhausted = response_repos.headers.get(
                    "X-RateLimit-Remaining") == "0"
                if len(repos) < 100:
                    break
                if exhausted:
                    raise RuntimeError("Rate Limit Reached!")
                page += 1
            all_repos[user_id] = {
                "username": username,
                "repositories": user_repos
            }
            save_repos(all_repos)
            if exhausted:
                raise RuntimeError("Rate Limit Reached!")
        return all_repos


def extract_languages(users_limit, repos_limit):
    repos_load = load_repos()
    users_load = load_users()
    total_languages = {}
    language_percentages = {}
    rate_limit_reached = False
    skipped = 0
    for i in list(users_load)[:users_limit]:
        if i not in repos_load:
            continue
        for j in repos_load[i]["repositories"][:repos_limit]:
            response = api_request(j["languages_url"])
            if response is None:
                skipped += 1
                continue
            remaining = response.headers.get("X-RateLimit-Remaining")
            limit = response.headers.get("X-RateLimit-Limit")
            used = response.headers.get("X-RateLimit-Used")
            print(f"Repository: {j['name']}")
            print(f"Status: {response.status_code}")
            print(f"Remaining: {remaining}")
            print(f"Limit: {limit}")
            print(f"Used: {used}")
            if is_rate_limited(response):
                print("Rate Limit Reached!")
                rate_limit_reached = True
                break
            response.raise_for_status()
            languages = response.json()
            print(languages)
            for language, size in languages.items():
                previous_size = total_languages.get(language, 0)
                total_languages[language] = previous_size + size
            if remaining is not None and int(remaining) == 0:
                print("Rate Limit Reached!")
                rate_limit_reached = True
                break
        if rate_limit_reached:
            break
    total_bytes = sum(total_languages.values())
    if rate_limit_reached or skipped:
        print("Warning: Language statistics may be incomplete.")
    if skipped:
        print(f"Skipped repositories: {skipped}")
    if total_bytes > 0:
        for language, size in total_languages.items():
            language_percentages[language] = (size / total_bytes) * 100
        print(language_percentages)
        sorted_language_percentage = sorted(
            language_percentages.items(), key=lambda item: item[1], reverse=True
        )
        print(sorted_language_percentage)
    print(f"Total bytes: {total_bytes}")
    statistics = {}
    statistics["total_bytes"] = total_bytes
    statistics["languages"] = {}
    for language, size in total_languages.items():
        statistics["languages"][language] = {
            "bytes": size,
            "percentage": language_percentages.get(language, 0.0)
        }
    return statistics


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


def save_statistics(statistics):
    with open("statistics.json", "w") as file:
        json.dump(statistics, file, indent=4)


def save_csv(statistics):
    with open("statistics.csv", "w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["Language", "Bytes", "Percentage"])
        for language, data in statistics["languages"].items():
            writer.writerow([language, data["bytes"], data["percentage"]])

# bar chart


def create_bar_chart(statistics):
    languages = []
    percentages = []
    sorted_languages = sorted(
        statistics["languages"].items(),
        key=lambda item: item[1]["percentage"],
        reverse=True
    )
    top_languages = sorted_languages[:15]
    for language, percentage in top_languages:
        languages.append(language)
        percentages.append(percentage["percentage"])

    plt.figure(figsize=(10, 8))
    plt.bar(languages, percentages)
    plt.title("GitHub Language Analyzer")
    plt.xlabel("Languages")
    plt.ylabel("Percentages")
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.savefig("languages_bar.png")
    plt.show()
    plt.close()


# pie chart


def create_pie_chart(statistics):
    languages = []
    percentages = []

    sorted_languages = sorted(
        statistics["languages"].items(),
        key=lambda item: item[1]["percentage"],
        reverse=True
    )

    for language, data in sorted_languages[:10]:
        languages.append(language)
        percentages.append(data["percentage"])

    other_percentage = sum(
        data["percentage"]
        for language, data in sorted_languages[10:]
    )

    if other_percentage > 0:
        languages.append("Other")
        percentages.append(other_percentage)

    if not percentages or sum(percentages) <= 0:
        return

    plt.figure(figsize=(12, 8))

    wedges, _, _ = plt.pie(
        percentages,
        autopct=lambda p: f"{p:.1f}%" if p >= 3 else "",
        startangle=90,
        pctdistance=0.75,
        counterclock=False
    )

    plt.legend(
        wedges,
        [
            f"{language}: {percentage:.2f}%"
            for language, percentage in zip(languages, percentages)
        ],
        title="Languages",
        loc="center left",
        bbox_to_anchor=(1, 0.5)
    )

    plt.title("GitHub Language Distribution")
    plt.axis("equal")
    plt.tight_layout()
    plt.savefig("languages_pie.png", dpi=300, bbox_inches="tight")
    plt.show()
    plt.close()


def main():
    args = arg_parse()
    old_users = load_users()
    users, exhausted = get_users()
    new_users = extract_usernames(users)
    old_users.update(new_users)
    save_users(old_users)
    if exhausted:
        raise RuntimeError("Rate Limit Reached!")
    extract_repos(args.users)
    statistics = extract_languages(args.users, args.repos)
    save_statistics(statistics)
    save_csv(statistics)
    create_bar_chart(statistics)
    create_pie_chart(statistics)
    print(statistics)
    print(f"Total users: {len(old_users)}")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"Error message: {e}")
        print(f"Error type: {type(e).__name__}")
