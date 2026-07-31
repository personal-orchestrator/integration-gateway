# Integration Gateway

This microservice consumes parsed "ToDo" tasks from the `extractor.todos.created` NATS queue and automatically provisions them inside Google Tasks.

## Architecture & Security Decisions

**OAuth Desktop Flow vs. Web Server Callback**
To keep the attack surface to an absolute minimum, this integration gateway runs headlessly. I intentionally opted *not* to build a public-facing web server to handle standard OAuth callback routes. Instead, authentication is done through a one-off Desktop App OAuth flow locally. This generated credential (`token.json`) is then mounted into the cluster as a Kubernetes Secret. This completely decouples the headless worker from the public internet, significantly limiting the attack surface.

## Usage & Deployment

### 1. Generating the Token

You will need a `credentials.json` from the Google Cloud Console. To get this:
1. Go to the [Google Cloud Console](https://console.cloud.google.com/).
2. Create or select a project.
3. Enable the **Google Tasks API**.
4. Go to **APIs & Services > Credentials**.
5. Click **Create Credentials** > **OAuth client ID**.
6. Set the Application type to **Desktop app**, give it a name, and create it.
7. Download the JSON file, rename it to `credentials.json`, and place it in this directory.

Then, run the token generation script locally:

```bash
uv run python scripts/generate_token.py
```

This will open your browser to log in with your Google Account. Once authenticated, a `token.json` file is generated.

### 2. Provision the Kubernetes Secret

Mount the generated token into K3s so the worker can read it:

```bash
kubectl create secret generic google-token \
  --namespace=personal-orchestrator \
  --from-file=token.json=token.json
```

### 3. Deploying

Build and deploy the image:

```bash
./build_image.sh
# Then apply your kustomization
```

## Future Work

- **Fuzzy Matching**: Currently, I perform strict string-based exact matching to determine if a task already exists. I need to implement fuzzy matching or normalization (both when producing the tasks and when searching) to prevent slight variations of the same spoken task from creating duplicates.
- **Improved Reminders**: I map parsed dates directly to the Google Tasks `due` field using `dateparser`. Further improvements to datetime contextualization might be needed.
