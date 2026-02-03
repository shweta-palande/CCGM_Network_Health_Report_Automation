from flask import Flask, jsonify, render_template
from flask_cors import CORS
import requests
import time
import os
from requests.auth import HTTPBasicAuth
import urllib3

# Disable SSL warnings if needed
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

app = Flask(__name__)
CORS(app)

# Environment variables

BASE_URL= (os.getenv('BASE_URL', "").rstrip("/"))                   
CCGM_USERNAME= (os.getenv('CCGM_USERNAME'))          
PASSWORD= (os.getenv('CCGM_PASSWORD'))                   
VERIFY_SSL= False                 # Set to True if you want to verify SSL certificates

# Current time in epoch milliseconds
end_time = int(time.time() * 1000)

# 7 days ago in epoch milliseconds
start_time = end_time - (7 * 24 * 60 * 60 * 1000)

def get_token():  
    """Get authentication token from the network API"""
    try:
        token_response = requests.post(
            f"{BASE_URL}/dna/system/api/v1/auth/token",
            auth=HTTPBasicAuth(
                username=CCGM_USERNAME,
                password=PASSWORD
            ),
            headers={'content-type': 'application/json', "User-Agent": "CLEU-CCGM-Reports/1.0"},
            verify=VERIFY_SSL,
            timeout=10
        )
        token_response.raise_for_status()
        data = token_response.json()
        return data["Token"]

    except requests.exceptions.RequestException as e:
        print(f"Error getting token: {e}")
        return None
    except KeyError as e:
        print(f"Token not found in response: {e}")
        return None



def get_network_summary(token):
    """Get network summary data using the authentication token"""
    if not token:
        return None
    
    try:
        network_response = requests.get(
            f"{BASE_URL}/data/api/v1/aggregateSummaries/networkSummary",
            headers={
                "X-Auth-Token": token,
                "Content-type": "application/json",
                "User-Agent": "CLEU-CCGM-Reports/1.0"
            },
            params={
                "startTime": start_time,
                "endTime": end_time
            },
            verify=VERIFY_SSL,
            timeout=30
        )
        network_response.raise_for_status()
        network_summary = network_response.json()

        controllers_response = requests.get(
            f"{BASE_URL}/globalManager/system/api/v1/controllers",
            headers={
                "X-Auth-Token": token,
                "Content-type": "application/json",
                "User-Agent": "CLEU-CCGM-Reports/1.0"
            },
            verify=VERIFY_SSL,
            timeout=30
        )
        controllers_response.raise_for_status()
        controllers_data = controllers_response.json()

        # alerts_response = requests.get(
        #     f"{BASE_URL}/data/api/v1/alerts",
        #     headers={
        #         "X-Auth-Token": token,
        #         "Content-type": "application/json",
        #         "User-Agent": "CLEU-CCGM-Reports/1.0"
        #     },
        #     params={
        #         "startTime": start_time,
        #         "endTime": end_time
        #     },
        #     verify=VERIFY_SSL,
        #     timeout=30
        # )
        # alerts_response.raise_for_status()
        # alerts_data = alerts_response.json()


        return {
        "networkSummary": network_summary,
        "controllers": controllers_data
        # "alerts": alerts_data
    }

    except requests.exceptions.RequestException as e:
        print(f"Error getting network summary or Controllers data or alerts data: {e}")
        return None


@app.route('/')
def index():
    """Serve the main dashboard page"""
    return render_template('index.html')


@app.route('/api/network-summary', methods=['GET'])
def api_network_summary():
    """API endpoint to get network summary data"""
    try:
        token = get_token()
        if not token:
            return jsonify({
                'error': 'Failed to authenticate with network API',
                'message': 'Unable to obtain authentication token'
            }), 401
        
        network_data = get_network_summary(token)
        if not network_data:
            return jsonify({
                'error': 'Failed to fetch network data',
                'message': 'Unable to retrieve network summary from API'
            }), 500
        
        return jsonify(network_data)
    
    except Exception as e:
        print(f"Unexpected error in API endpoint: {e}")
        return jsonify({
            'error': 'Internal server error',
            'message': str(e)
        }), 500


@app.route('/api/health', methods=['GET'])
def api_health():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'message': 'Network API server is running',
        'endpoints': {
            'network_summary': '/api/network-summary',
            'health': '/api/health',
            'dashboard': '/'
        }
    })


@app.errorhandler(404)
def not_found(error):
    return jsonify({
        'error': 'Not found',
        'message': 'The requested endpoint does not exist',
        'available_endpoints': ['/api/network-summary', '/api/health', '/']
    }), 404


@app.errorhandler(500)
def internal_error(error):
    return jsonify({
        'error': 'Internal server error',
        'message': 'An unexpected error occurred on the server'
    }), 500


if __name__ == '__main__':
    print("🚀 Starting Network Dashboard API Server...")
    print(f"📊 Dashboard will be available at: http://localhost:5000")
    print(f"🔌 API endpoint: http://localhost:5000/api/network-summary")
    print(f"💚 Health check: http://localhost:5000/api/health")
    print("\n🔧 Configuration:")
    print(f"   Network API: {BASE_URL}")
    print(f"   Username: {CCGM_USERNAME}")
    print(f"   SSL Verify: {VERIFY_SSL}")
    print("\n🔧 To customize configuration, edit the NETWORK_CONFIG dictionary above")
    print("📋 Make sure to update your actual network credentials and IP address!")
    print("\n" + "="*60)
 
    app.run(
        debug=True,
        host='0.0.0.0',
        port=5000,
        threaded=True
    )