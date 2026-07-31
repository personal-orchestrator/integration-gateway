import os
from google_auth_oauthlib.flow import InstalledAppFlow

# If modifying these scopes, delete the file token.json.
SCOPES = ["https://www.googleapis.com/auth/tasks"]

def main():
    """Generates a token.json for Google Tasks API using Desktop App flow."""
    creds = None
    
    # The file credentials.json must be downloaded from Google Cloud Console
    # for a "Desktop app" OAuth 2.0 Client ID.
    if not os.path.exists("credentials.json"):
        print("Please download your OAuth client secret JSON file from Google Cloud Console.")
        print("Rename it to 'credentials.json' and place it in this directory.")
        return

    print("Initiating OAuth flow. Please log in via your browser...")
    flow = InstalledAppFlow.from_client_secrets_file("credentials.json", SCOPES)
    creds = flow.run_local_server(port=0)

    # Save the credentials for the next run
    with open("token.json", "w") as token:
        token.write(creds.to_json())
    
    print("\nSuccessfully generated token.json!")
    print("You can now mount this file into your Kubernetes cluster:")
    print("  kubectl create secret generic google-token --namespace=personal-orchestrator --from-file=token.json=token.json")

if __name__ == "__main__":
    main()
