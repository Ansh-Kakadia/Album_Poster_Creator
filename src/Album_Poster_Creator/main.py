from agent import run_agent

def main():
    url = input("Spotify album url: ")
    user_preferences = input("Any additional preferences? (Leave blank if you have none): ")
    
    run_agent(url, user_preferences)


if __name__ == '__main__':
    main()