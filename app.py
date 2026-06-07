from flask import Flask, redirect, request, session
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
import os

app = Flask(__name__)
app.secret_key = 'secret123'

CLIENT_SECRET_FILE = 'credentials.json'
SCOPES = ['https://www.googleapis.com/auth/gmail.readonly']

def get_flow():
    return Flow.from_client_secrets_file(
        CLIENT_SECRET_FILE,
        scopes=SCOPES,
        redirect_uri='http://localhost:5000/callback'
    )

@app.route('/')
def home():
    return '''
    <html>
    <head>
        <style>
            body { font-family: Arial; display: flex; justify-content: center; align-items: center; height: 100vh; margin: 0; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); }
            .container { text-align: center; background: white; padding: 40px; border-radius: 10px; box-shadow: 0 10px 25px rgba(0,0,0,0.2); }
            h1 { color: #333; }
            .login-btn { display: inline-block; padding: 12px 30px; background-color: #4285F4; color: white; text-decoration: none; border-radius: 5px; font-size: 16px; cursor: pointer; }
            .login-btn:hover { background-color: #357ae8; }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>Access Gmail Messages</h1>
            <p>Click the button below to grant access to your Gmail account</p>
            <a href="/login" class="login-btn">Login with Google</a>
        </div>
    </body>
    </html>
    '''

@app.route('/login')
def login():
    flow = get_flow()
    authorization_url, state = flow.authorization_url()
    session['state'] = state
    return redirect(authorization_url)

@app.route('/callback')
def callback():
    try:
        state = session['state']
        flow = get_flow()
        flow.fetch_token(authorization_response=request.url)
        credentials = flow.credentials
        
        service = build('gmail', 'v1', credentials=credentials)
        results = service.users().messages().list(userId='me', maxResults=10).execute()
        messages = results.get('messages', [])
        
        html = '<html><head><style>body { font-family: Arial; max-width: 800px; margin: 0 auto; padding: 20px; background-color: #f5f5f5; } .container { background: white; padding: 30px; border-radius: 10px; } h1 { color: #333; text-align: center; } .message { background-color: #f9f9f9; padding: 15px; margin-bottom: 15px; border-left: 4px solid #4285F4; }</style></head><body><div class="container"><h1>Your Gmail Messages</h1><p style="text-align:center;">Total: <strong>' + str(len(messages)) + '</strong> messages</p>'
        
        for msg in messages:
            message_detail = service.users().messages().get(userId='me', id=msg['id'], format='full').execute()
            headers = message_detail['payload']['headers']
            subject = next((h['value'] for h in headers if h['name'] == 'Subject'), 'No Subject')
            sender = next((h['value'] for h in headers if h['name'] == 'From'), 'Unknown')
            date = next((h['value'] for h in headers if h['name'] == 'Date'), 'Unknown')
            
            html += f'<div class="message"><p><strong>From:</strong> {sender}</p><p><strong>Subject:</strong> {subject}</p><p><strong>Date:</strong> {date}</p></div>'
        
        html += '</div></body></html>'
        return html
    
    except Exception as e:
        return f'<h1>Error: {str(e)}</h1>'

if __name__ == '__main__':
    app.run(debug=True, port=5000, host='0.0.0.0')
