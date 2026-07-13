#!/usr/bin/env python3
"""
STUN Discovery Server

Manages peer registration and discovery via HTTP.
"""

from flask import Flask, request, jsonify
from typing import Dict, Optional
import logging
from datetime import datetime

app = Flask(__name__)
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# In-memory storage for peer information
# Format: {username: {ip: str, port: int, registered_at: str}}
peers_database: Dict[str, dict] = {}


@app.route('/register', methods=['POST'])
def register_peer():
    """
    Register a peer with the STUN server
    Expected JSON body:
    {
        "username": "unique_username",
        "ip": "192.168.1.100",
        "port": 5000
    }
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({"error": "No data provided"}), 400
        
        username = data.get('username')
        ip = data.get('ip')
        port = data.get('port')
        
        # Validate required fields
        if not username or not ip or not port:
            return jsonify({
                "error": "Missing required fields",
                "required": ["username", "ip", "port"]
            }), 400
        
        # Validate port is numeric
        try:
            port = int(port)
            if port < 1024 or port > 65535:
                return jsonify({"error": "Port must be between 1024 and 65535"}), 400
        except ValueError:
            return jsonify({"error": "Port must be a valid number"}), 400
        
        # Check if username already exists
        if username in peers_database:
            # Update existing peer
            peers_database[username] = {
                "ip": ip,
                "port": port,
                "registered_at": datetime.now().isoformat(),
                "status": "online"
            }
            logger.info(f"Updated peer: {username} at {ip}:{port}")
            return jsonify({
                "message": "Peer updated successfully",
                "username": username
            }), 200
        else:
            # Register new peer
            peers_database[username] = {
                "ip": ip,
                "port": port,
                "registered_at": datetime.now().isoformat(),
                "status": "online"
            }
            logger.info(f"Registered new peer: {username} at {ip}:{port}")
            return jsonify({
                "message": "Peer registered successfully",
                "username": username
            }), 201
    
    except Exception as e:
        logger.error(f"Error in register_peer: {str(e)}")
        return jsonify({"error": "Internal server error"}), 500


@app.route('/peers', methods=['GET'])
def get_all_peers():
    """
    Get a list of all registered peers
    Returns JSON array of peer information
    """
    try:
        peers_list = []
        for username, info in peers_database.items():
            peers_list.append({
                "username": username,
                "ip": info["ip"],
                "port": info["port"],
                "status": info.get("status", "online")
            })
        
        logger.info(f"Returned list of {len(peers_list)} peers")
        return jsonify({
            "peers": peers_list,
            "count": len(peers_list)
        }), 200
    
    except Exception as e:
        logger.error(f"Error in get_all_peers: {str(e)}")
        return jsonify({"error": "Internal server error"}), 500


@app.route('/peerinfo', methods=['GET'])
def get_peer_info():
    """
    Get information about a specific peer
    Query parameter: username
    Example: /peerinfo?username=alice
    """
    try:
        username = request.args.get('username')
        
        if not username:
            return jsonify({"error": "Username parameter is required"}), 400
        
        if username not in peers_database:
            return jsonify({"error": f"Peer '{username}' not found"}), 404
        
        peer_info = peers_database[username]
        logger.info(f"Retrieved info for peer: {username}")
        
        return jsonify({
            "username": username,
            "ip": peer_info["ip"],
            "port": peer_info["port"],
            "status": peer_info.get("status", "online"),
            "registered_at": peer_info.get("registered_at")
        }), 200
    
    except Exception as e:
        logger.error(f"Error in get_peer_info: {str(e)}")
        return jsonify({"error": "Internal server error"}), 500


@app.route('/unregister', methods=['POST'])
def unregister_peer():
    """
    Unregister a peer from the STUN server
    Expected JSON body: {"username": "username"}
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({"error": "No data provided"}), 400
        
        username = data.get('username')
        
        if not username:
            return jsonify({"error": "Username is required"}), 400
        
        if username in peers_database:
            del peers_database[username]
            logger.info(f"Unregistered peer: {username}")
            return jsonify({"message": f"Peer '{username}' unregistered successfully"}), 200
        else:
            return jsonify({"error": f"Peer '{username}' not found"}), 404
    
    except Exception as e:
        logger.error(f"Error in unregister_peer: {str(e)}")
        return jsonify({"error": "Internal server error"}), 500


@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        "status": "healthy",
        "peers_count": len(peers_database),
        "timestamp": datetime.now().isoformat()
    }), 200


if __name__ == '__main__':
    logger.info("Starting STUN Server on port 8000")
    app.run(host='0.0.0.0', port=8000, debug=True)
