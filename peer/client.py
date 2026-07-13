#!/usr/bin/env python3
"""
Peer Client

P2P chat application. Each peer acts as both a TCP server and client.
"""

import socket
import threading
import requests
import json
import sys
import time
import os
from typing import Optional, Dict
import logging
from queue import Queue, Empty

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class Peer:
    def __init__(self, username: str, stun_server: str, tcp_port: int):
        self.username = username
        self.stun_server = stun_server
        self.tcp_port = tcp_port
        self.tcp_server_socket: Optional[socket.socket] = None
        self.active_connection: Optional[socket.socket] = None
        self.connected_peer: Optional[str] = None
        self.is_running = True
        self.server_thread: Optional[threading.Thread] = None
        self.in_chat = False
        # Current pending call (only one at a time)
        self.pending_call = None
        self.pending_call_lock = threading.Lock()
        
    def get_local_ip(self) -> str:
        """Get the local IP address"""
        # Check if running in Docker (STUN_SERVER env var set)
        if os.environ.get('STUN_SERVER'):
            # Running in Docker - get actual container IP
            try:
                s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                s.connect(("8.8.8.8", 80))
                local_ip = s.getsockname()[0]
                s.close()
                return local_ip
            except Exception:
                pass
        # Local testing - use localhost
        return "127.0.0.1"
    
    def register_with_stun(self) -> bool:
        """Register this peer with the STUN server"""
        try:
            local_ip = self.get_local_ip()
            data = {
                "username": self.username,
                "ip": local_ip,
                "port": self.tcp_port
            }
            
            response = requests.post(
                f"{self.stun_server}/register",
                json=data,
                timeout=5
            )
            
            if response.status_code in [200, 201]:
                logger.info(f"Successfully registered as {self.username} at {local_ip}:{self.tcp_port}")
                return True
            else:
                logger.error(f"Failed to register: {response.json()}")
                return False
        except Exception as e:
            logger.error(f"Error registering with STUN server: {e}")
            return False
    
    def get_all_peers(self) -> list:
        """Get list of all peers from STUN server"""
        try:
            response = requests.get(f"{self.stun_server}/peers", timeout=5)
            if response.status_code == 200:
                data = response.json()
                peers = data.get('peers', [])
                return [p for p in peers if p['username'] != self.username]
            else:
                logger.error(f"Failed to get peers: {response.text}")
                return []
        except Exception as e:
            logger.error(f"Error getting peers: {e}")
            return []
    
    def get_peer_info(self, username: str) -> Optional[Dict]:
        """Get information about a specific peer"""
        try:
            response = requests.get(
                f"{self.stun_server}/peerinfo",
                params={"username": username},
                timeout=5
            )
            if response.status_code == 200:
                return response.json()
            else:
                logger.error(f"Failed to get peer info: {response.text}")
                return None
        except Exception as e:
            logger.error(f"Error getting peer info: {e}")
            return None
    
    def start_tcp_server(self):
        """Start TCP server to accept incoming connections"""
        try:
            self.tcp_server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.tcp_server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.tcp_server_socket.bind(('0.0.0.0', self.tcp_port))
            self.tcp_server_socket.listen(5)
            self.tcp_server_socket.settimeout(1.0)
            
            logger.info(f"TCP server listening on port {self.tcp_port}")
            
            while self.is_running:
                try:
                    client_socket, address = self.tcp_server_socket.accept()
                    logger.info(f"Incoming connection from {address}")
                    
                    threading.Thread(
                        target=self.handle_incoming_connection,
                        args=(client_socket, address),
                        daemon=True
                    ).start()
                except socket.timeout:
                    continue
                except Exception as e:
                    if self.is_running:
                        logger.error(f"Error accepting connection: {e}")
        except Exception as e:
            logger.error(f"Error starting TCP server: {e}")
        finally:
            if self.tcp_server_socket:
                self.tcp_server_socket.close()
    
    def handle_incoming_connection(self, client_socket: socket.socket, address):
        """Handle an incoming connection request"""
        try:
            data = client_socket.recv(1024).decode('utf-8')
            if not data:
                client_socket.close()
                return
            
            request = json.loads(data)
            caller_username = request.get('username')
            message_type = request.get('type')
            
            if message_type == 'call_request':
                logger.info(f"Call request from {caller_username}")
                
                # Store pending call
                with self.pending_call_lock:
                    # Close old pending call if exists
                    if self.pending_call:
                        try:
                            old_socket = self.pending_call.get('socket')
                            if old_socket:
                                response = {'type': 'call_response', 'accepted': False, 'username': self.username}
                                old_socket.send(json.dumps(response).encode('utf-8'))
                                old_socket.close()
                        except:
                            pass
                    
                    self.pending_call = {
                        'username': caller_username,
                        'socket': client_socket,
                        'address': address,
                        'time': time.time()
                    }
                
                print(f"\n{'='*50}")
                print(f"📞 INCOMING CALL from {caller_username}!")
                print(f"{'='*50}")
                print(f"Type '3' to answer the call")
                print("> ", end='', flush=True)
            
        except Exception as e:
            logger.error(f"Error handling incoming connection: {e}")
            if client_socket:
                client_socket.close()
    
    def process_pending_call(self):
        """Process a pending incoming call"""
        with self.pending_call_lock:
            if not self.pending_call:
                print("\nNo pending calls.")
                return
            
            call = self.pending_call
            self.pending_call = None
        
        caller_username = call['username']
        client_socket = call['socket']
        call_time = call['time']
        
        # Check if call is too old (more than 60 seconds)
        if time.time() - call_time > 60:
            print(f"\nCall from {caller_username} has expired.")
            try:
                client_socket.close()
            except:
                pass
            return
        
        print(f"\n📞 Call from: {caller_username}")
        choice = input("Accept? (yes/no): ").strip().lower()
        
        if choice in ['yes', 'y']:
            try:
                # Check if socket is still connected
                client_socket.setblocking(False)
                try:
                    # Try to peek if connection is still alive
                    client_socket.setblocking(True)
                except:
                    print(f"\n❌ {caller_username} has already disconnected.")
                    return
                
                # Accept the call
                response = {'type': 'call_response', 'accepted': True, 'username': self.username}
                client_socket.send(json.dumps(response).encode('utf-8'))
                
                self.active_connection = client_socket
                self.connected_peer = caller_username
                self.in_chat = True
                
                logger.info(f"Accepted call from {caller_username}")
                print(f"\n✅ Connected to {caller_username}!")
                print("Type messages below. Type 'quit' to end chat.\n")
                
                self.chat_loop()
                
            except Exception as e:
                logger.error(f"Error accepting call: {e}")
                print(f"\n❌ Failed to connect: {caller_username} may have disconnected.")
                try:
                    client_socket.close()
                except:
                    pass
        else:
            # Reject the call
            try:
                response = {'type': 'call_response', 'accepted': False, 'username': self.username}
                client_socket.send(json.dumps(response).encode('utf-8'))
                client_socket.close()
            except:
                pass
            print(f"❌ Call from {caller_username} rejected.")
    
    def connect_to_peer(self, peer_username: str) -> bool:
        """Connect to another peer"""
        try:
            peer_info = self.get_peer_info(peer_username)
            if not peer_info:
                print(f"Could not find peer: {peer_username}")
                return False
            
            peer_ip = peer_info['ip']
            peer_port = peer_info['port']
            
            logger.info(f"Attempting to connect to {peer_username} at {peer_ip}:{peer_port}")
            print(f"📞 Calling {peer_username}... (waiting for them to accept)")
            
            client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            client_socket.settimeout(60)  # 60 second timeout
            client_socket.connect((peer_ip, peer_port))
            
            request = {
                'type': 'call_request',
                'username': self.username
            }
            client_socket.send(json.dumps(request).encode('utf-8'))
            
            # Wait for response
            response_data = client_socket.recv(1024).decode('utf-8')
            response = json.loads(response_data)
            
            if response.get('accepted'):
                self.active_connection = client_socket
                self.connected_peer = peer_username
                self.in_chat = True
                logger.info(f"Successfully connected to {peer_username}")
                print(f"\n✅ {peer_username} accepted your call!")
                print("Type messages below. Type 'quit' to end chat.\n")
                return True
            else:
                print(f"\n❌ {peer_username} rejected your call.")
                client_socket.close()
                return False
                
        except socket.timeout:
            logger.error(f"Connection to {peer_username} timed out")
            print(f"\n⏰ {peer_username} did not respond (timeout).")
            return False
        except Exception as e:
            logger.error(f"Error connecting to peer: {e}")
            print(f"Failed to connect to {peer_username}: {e}")
            return False
    
    def send_message(self, message: str):
        """Send a message to the connected peer"""
        try:
            if not self.active_connection:
                return False
            
            message_data = {
                'type': 'message',
                'from': self.username,
                'content': message,
                'timestamp': time.time()
            }
            
            self.active_connection.send(json.dumps(message_data).encode('utf-8'))
            return True
            
        except Exception as e:
            logger.error(f"Error sending message: {e}")
            return False
    
    def receive_messages(self, connection: socket.socket):
        """Receive messages from connected peer"""
        try:
            connection.settimeout(1.0)
            while self.is_running and self.in_chat and self.active_connection:
                try:
                    data = connection.recv(4096).decode('utf-8')
                    if not data:
                        print(f"\n[{self.connected_peer} disconnected]")
                        self.in_chat = False
                        break
                    
                    message = json.loads(data)
                    if message.get('type') == 'message':
                        print(f"\n💬 {message['from']}: {message['content']}")
                        print("> ", end='', flush=True)
                    elif message.get('type') == 'disconnect':
                        print(f"\n[{self.connected_peer} ended the chat]")
                        self.in_chat = False
                        break
                        
                except socket.timeout:
                    continue
                except Exception as e:
                    if self.is_running and self.in_chat:
                        logger.error(f"Error receiving message: {e}")
                        self.in_chat = False
                    break
        finally:
            pass
    
    def disconnect(self):
        """Disconnect from current peer"""
        try:
            self.in_chat = False
            if self.active_connection:
                try:
                    disconnect_msg = {'type': 'disconnect', 'username': self.username}
                    self.active_connection.send(json.dumps(disconnect_msg).encode('utf-8'))
                except:
                    pass
                try:
                    self.active_connection.close()
                except:
                    pass
                self.active_connection = None
            
            if self.connected_peer:
                logger.info(f"Disconnected from {self.connected_peer}")
                self.connected_peer = None
        except Exception as e:
            logger.error(f"Error during disconnect: {e}")
    
    def start(self):
        """Start the peer"""
        if not self.register_with_stun():
            print("Failed to register with STUN server. Exiting.")
            return
        
        self.server_thread = threading.Thread(target=self.start_tcp_server, daemon=True)
        self.server_thread.start()
        
        time.sleep(1)
        
        print(f"\n{'='*50}")
        print(f"  Welcome to P2P Chat, {self.username}!")
        print(f"{'='*50}")
        self.show_menu()
    
    def show_menu(self):
        """Show main menu"""
        while self.is_running:
            has_pending = self.pending_call is not None
            
            print("\n┌─────────────────────────────┐")
            print("│        MAIN MENU            │")
            print("├─────────────────────────────┤")
            print("│  1. List online peers       │")
            print("│  2. Call a peer             │")
            if has_pending:
                print("│  3. 📞 ANSWER CALL ⬅️        │")
            else:
                print("│  3. Answer incoming call    │")
            print("│  4. Quit                    │")
            print("└─────────────────────────────┘")
            
            if has_pending:
                print(f"\n⚡ You have an incoming call! Type '3' to answer.")
            
            choice = input("\n> ").strip()
            
            if choice == '1':
                self.list_peers()
            elif choice == '2':
                self.initiate_connection()
            elif choice == '3':
                self.process_pending_call()
            elif choice == '4':
                self.shutdown()
                break
            else:
                print("Invalid choice.")
    
    def list_peers(self):
        """List all available peers"""
        peers = self.get_all_peers()
        if not peers:
            print("\n📭 No other peers online.")
        else:
            print("\n┌─────────────────────────────────────┐")
            print("│         ONLINE PEERS                │")
            print("├─────────────────────────────────────┤")
            for peer in peers:
                print(f"│  • {peer['username']:15} ({peer['ip']}:{peer['port']})")
            print("└─────────────────────────────────────┘")
    
    def initiate_connection(self):
        """Initiate connection to a peer"""
        peers = self.get_all_peers()
        if not peers:
            print("\n📭 No other peers available.")
            return
        
        self.list_peers()
        peer_username = input("\nEnter username to call: ").strip()
        
        if peer_username == self.username:
            print("❌ You cannot call yourself!")
            return
        
        if self.connect_to_peer(peer_username):
            self.chat_loop()
    
    def chat_loop(self):
        """Main chat loop"""
        receive_thread = threading.Thread(
            target=self.receive_messages,
            args=(self.active_connection,),
            daemon=True
        )
        receive_thread.start()
        
        while self.in_chat and self.active_connection:
            try:
                message = input("> ").strip()
                if not self.in_chat:
                    break
                if message.lower() in ['quit', 'exit', 'bye']:
                    print("Ending chat...")
                    break
                elif message:
                    if not self.send_message(message):
                        print("Failed to send. Connection lost.")
                        break
            except (KeyboardInterrupt, EOFError):
                break
        
        self.disconnect()
        print("\n← Back to menu")
    
    def shutdown(self):
        """Shutdown the peer"""
        print("\nShutting down...")
        self.is_running = False
        self.in_chat = False
        self.disconnect()
        
        # Close pending call if any
        with self.pending_call_lock:
            if self.pending_call:
                try:
                    self.pending_call['socket'].close()
                except:
                    pass
                self.pending_call = None
        
        if self.tcp_server_socket:
            try:
                self.tcp_server_socket.close()
            except:
                pass
        
        try:
            requests.post(
                f"{self.stun_server}/unregister",
                json={"username": self.username},
                timeout=2
            )
        except:
            pass
        
        logger.info("Peer shutdown complete")
        print("Goodbye! 👋")


def main():
    if len(sys.argv) < 2:
        print("Usage: python client.py <username> [stun_server] [tcp_port]")
        print("Example: python client.py alice http://localhost:8000 5001")
        sys.exit(1)
    
    username = sys.argv[1]
    stun_server = sys.argv[2] if len(sys.argv) > 2 else "http://localhost:8000"
    tcp_port = int(sys.argv[3]) if len(sys.argv) > 3 else 5000 + hash(username) % 1000
    
    peer = Peer(username, stun_server, tcp_port)
    
    try:
        peer.start()
    except KeyboardInterrupt:
        print("\nInterrupted")
        peer.shutdown()
    except Exception as e:
        logger.error(f"Error: {e}")
        peer.shutdown()


if __name__ == '__main__':
    main()
