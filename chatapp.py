#!/usr/bin/env python3
"""
Local Network CLI Chat App
OS-agnostic chat application for local network communication
"""

import socket
import threading
import json
import time
import sys
import hashlib
from datetime import datetime
from enum import Enum

# ANSI Color codes
class Color:
    RESET = '\033[0m'
    BOLD = '\033[1m'
    DIM = '\033[2m'
    
    # Foreground colors
    BLACK = '\033[30m'
    RED = '\033[31m'
    GREEN = '\033[32m'
    YELLOW = '\033[33m'
    BLUE = '\033[34m'
    MAGENTA = '\033[35m'
    CYAN = '\033[36m'
    WHITE = '\033[37m'
    
    # Bright foreground colors
    BRIGHT_BLACK = '\033[90m'
    BRIGHT_RED = '\033[91m'
    BRIGHT_GREEN = '\033[92m'
    BRIGHT_YELLOW = '\033[93m'
    BRIGHT_BLUE = '\033[94m'
    BRIGHT_MAGENTA = '\033[95m'
    BRIGHT_CYAN = '\033[96m'
    BRIGHT_WHITE = '\033[97m'
    
    # Background colors
    BG_BLACK = '\033[40m'
    BG_RED = '\033[41m'
    BG_GREEN = '\033[42m'
    BG_YELLOW = '\033[43m'
    BG_BLUE = '\033[44m'
    BG_MAGENTA = '\033[45m'
    BG_CYAN = '\033[46m'
    BG_WHITE = '\033[47m'

def colorize(text, *colors):
    """Apply colors to text"""
    return ''.join(colors) + text + Color.RESET

def get_username_color(username):
    """Generate a consistent color for a username"""
    colors = [
        Color.BRIGHT_RED,
        Color.BRIGHT_GREEN,
        Color.BRIGHT_YELLOW,
        Color.BRIGHT_BLUE,
        Color.BRIGHT_MAGENTA,
        Color.BRIGHT_CYAN,
    ]
    # Use hash to consistently assign color
    idx = int(hashlib.md5(username.encode()).hexdigest(), 16) % len(colors)
    return colors[idx]

class LocalChat:
    def __init__(self, port=5555):
        self.port = port
        self.username = None
        self.user_id = None  # Unique identifier: username@ip
        self.peers = {}  # {user_id: {'username': str, 'ip': str, 'last_seen': timestamp}}
        self.active_dm = None  # Currently active DM user_id
        self.running = False
        self.local_ip = None
        
        # UDP socket for discovery and broadcasting
        self.udp_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.udp_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.udp_sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        
        # TCP socket for direct messages
        self.tcp_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.tcp_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        
    def get_local_ip(self):
        """Get the local IP address"""
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            return ip
        except:
            return "127.0.0.1"
    
    def print_banner(self):
        """Print epic startup banner"""
        banner = f"""
{colorize('═══════════════════════════════════════════════════════════════                                                         ', Color.BRIGHT_CYAN, Color.BOLD)}
{colorize('', Color.BRIGHT_CYAN, Color.BOLD)}  {colorize('██╗      ██████╗  ██████╗ █████╗ ██╗      ██████╗██╗  ██╗ █████╗ ████████╗', Color.BRIGHT_MAGENTA, Color.BOLD)}  {colorize('', Color.BRIGHT_CYAN, Color.BOLD)}
{colorize('', Color.BRIGHT_CYAN, Color.BOLD)}  {colorize('██║     ██╔═══██╗██╔════╝██╔══██╗██║     ██╔════╝██║  ██║██╔══██╗╚══██╔══╝', Color.BRIGHT_MAGENTA, Color.BOLD)}  {colorize('', Color.BRIGHT_CYAN, Color.BOLD)}
{colorize('', Color.BRIGHT_CYAN, Color.BOLD)}  {colorize('██║     ██║   ██║██║     ███████║██║     ██║     ███████║███████║   ██║   ', Color.BRIGHT_MAGENTA, Color.BOLD)}  {colorize('', Color.BRIGHT_CYAN, Color.BOLD)}
{colorize('', Color.BRIGHT_CYAN, Color.BOLD)}  {colorize('██║     ██║   ██║██║     ██╔══██║██║     ██║     ██╔══██║██╔══██║   ██║   ', Color.BRIGHT_MAGENTA, Color.BOLD)}  {colorize('', Color.BRIGHT_CYAN, Color.BOLD)}
{colorize('', Color.BRIGHT_CYAN, Color.BOLD)}  {colorize('███████╗╚██████╔╝╚██████╗██║  ██║███████╗╚██████╗██║  ██║██║  ██║   ██║   ', Color.BRIGHT_MAGENTA, Color.BOLD)}  {colorize('', Color.BRIGHT_CYAN, Color.BOLD)}
{colorize('', Color.BRIGHT_CYAN, Color.BOLD)}  {colorize('╚══════╝ ╚═════╝  ╚═════╝╚═╝  ╚═╝╚══════╝ ╚═════╝╚═╝  ╚═╝╚═╝  ╚═╝   ╚═╝   ', Color.BRIGHT_MAGENTA, Color.BOLD)}  {colorize('', Color.BRIGHT_CYAN, Color.BOLD)}
{colorize('═══════════════════════════════════════════════════════════════                                                        ', Color.BRIGHT_CYAN, Color.BOLD)}
{colorize('', Color.BRIGHT_CYAN, Color.BOLD)}  {colorize('🌐 Peer-to-Peer Local Network Chat', Color.BRIGHT_YELLOW, Color.BOLD)}                         {colorize('', Color.BRIGHT_CYAN, Color.BOLD)}
{colorize('', Color.BRIGHT_CYAN, Color.BOLD)}  {colorize(f'👤 User: {self.username}', Color.BRIGHT_GREEN)}                                          {colorize('', Color.BRIGHT_CYAN, Color.BOLD)}
{colorize('', Color.BRIGHT_CYAN, Color.BOLD)}  {colorize(f'📍 IP: {self.local_ip}', Color.BRIGHT_BLUE)}                                     {colorize('', Color.BRIGHT_CYAN, Color.BOLD)}
{colorize('', Color.BRIGHT_CYAN, Color.BOLD)}  {colorize(f'🆔 ID: {self.user_id}', Color.BRIGHT_CYAN)}                              {colorize('', Color.BRIGHT_CYAN, Color.BOLD)}
{colorize('═══════════════════════════════════════════════════════════════', Color.BRIGHT_CYAN, Color.BOLD)}
"""
        print(banner)
    
    def start(self, username):
        """Start the chat application"""
        self.username = username
        self.local_ip = self.get_local_ip()
        self.user_id = f"{username}@{self.local_ip}"
        self.running = True
        
        # Bind UDP socket
        self.udp_sock.bind(('', self.port))
        
        # Bind TCP socket
        self.tcp_sock.bind((self.local_ip, self.port + 1))
        self.tcp_sock.listen(5)
        
        self.print_banner()
        
        # Start background threads
        threading.Thread(target=self.udp_listener, daemon=True).start()
        threading.Thread(target=self.tcp_listener, daemon=True).start()
        threading.Thread(target=self.announce_presence, daemon=True).start()
        threading.Thread(target=self.cleanup_peers, daemon=True).start()
        
        # Give time for initial discovery
        time.sleep(1)
        self.print_help()
        
        # Main input loop
        self.input_loop()
    
    def udp_listener(self):
        """Listen for UDP broadcast messages"""
        while self.running:
            try:
                data, addr = self.udp_sock.recvfrom(1024)
                self.handle_udp_message(data, addr[0])
            except:
                pass
    
    def handle_udp_message(self, data, ip):
        """Handle incoming UDP messages"""
        try:
            msg = json.loads(data.decode())
            msg_type = msg.get('type')
            
            if msg_type == 'announce':
                username = msg.get('username')
                sender_ip = msg.get('ip')
                user_id = f"{username}@{sender_ip}"
                
                if user_id != self.user_id:
                    is_new = user_id not in self.peers
                    
                    # Check for username collision
                    if is_new:
                        collision = False
                        for existing_id, info in self.peers.items():
                            if info['username'] == username and info['ip'] != sender_ip:
                                collision = True
                                break
                        
                        if collision:
                            self.print_warning(
                                f"Username collision detected! '{username}' is already in use.\n"
                                f"  Existing: {username}@{info['ip']}\n"
                                f"  New: {user_id}"
                            )
                    
                    if is_new:
                        self.print_system(f"{colorize('✓', Color.BRIGHT_GREEN, Color.BOLD)} {colorize(username, get_username_color(username), Color.BOLD)} joined the network", "join")
                    
                    self.peers[user_id] = {
                        'username': username,
                        'ip': sender_ip,
                        'last_seen': time.time()
                    }
            
            elif msg_type == 'broadcast':
                username = msg.get('username')
                sender_ip = msg.get('ip')
                user_id = f"{username}@{sender_ip}"
                message = msg.get('message')
                
                if user_id != self.user_id:
                    timestamp = datetime.now().strftime("%H:%M:%S")
                    print(f"\n{colorize('┌─', Color.BRIGHT_BLACK)}[{colorize(timestamp, Color.BRIGHT_BLUE)}] {colorize('@all', Color.BRIGHT_YELLOW, Color.BOLD)}")
                    print(f"{colorize('│', Color.BRIGHT_BLACK)} {colorize(username, get_username_color(username), Color.BOLD)}: {message}")
                    print(f"{colorize('└─', Color.BRIGHT_BLACK)}")
                    print(f"{self.get_prompt()}", end='', flush=True)
        except:
            pass
    
    def tcp_listener(self):
        """Listen for TCP direct messages"""
        while self.running:
            try:
                conn, addr = self.tcp_sock.accept()
                threading.Thread(target=self.handle_tcp_connection, 
                               args=(conn, addr), daemon=True).start()
            except:
                pass
    
    def handle_tcp_connection(self, conn, addr):
        """Handle incoming TCP connection"""
        try:
            data = conn.recv(4096)
            msg = json.loads(data.decode())
            
            if msg.get('type') == 'dm':
                sender = msg.get('username')
                sender_ip = msg.get('ip')
                message = msg.get('message')
                timestamp = datetime.now().strftime("%H:%M:%S")
                
                print(f"\n{colorize('┌─', Color.BRIGHT_MAGENTA)}[{colorize(timestamp, Color.BRIGHT_BLUE)}] {colorize('📨 DM', Color.BRIGHT_MAGENTA, Color.BOLD)}")
                print(f"{colorize('│', Color.BRIGHT_MAGENTA)} {colorize('From:', Color.BRIGHT_WHITE)} {colorize(sender, get_username_color(sender), Color.BOLD)} {colorize(f'({sender_ip})', Color.DIM)}")
                print(f"{colorize('│', Color.BRIGHT_MAGENTA)} {message}")
                print(f"{colorize('└─', Color.BRIGHT_MAGENTA)}")
                print(f"{self.get_prompt()}", end='', flush=True)
        except:
            pass
        finally:
            conn.close()
    
    def announce_presence(self):
        """Periodically announce presence on the network"""
        while self.running:
            try:
                message = json.dumps({
                    'type': 'announce',
                    'username': self.username,
                    'ip': self.local_ip
                })
                self.udp_sock.sendto(message.encode(), 
                                    ('<broadcast>', self.port))
            except:
                pass
            time.sleep(5)
    
    def cleanup_peers(self):
        """Remove peers that haven't been seen recently"""
        while self.running:
            current_time = time.time()
            to_remove = []
            
            for user_id, info in self.peers.items():
                if current_time - info['last_seen'] > 15:
                    to_remove.append(user_id)
            
            for user_id in to_remove:
                username = self.peers[user_id]['username']
                self.print_system(f"{colorize('✗', Color.BRIGHT_RED, Color.BOLD)} {colorize(username, get_username_color(username), Color.BOLD)} left the network", "leave")
                del self.peers[user_id]
            
            time.sleep(5)
    
    def send_broadcast(self, message):
        """Send broadcast message to all peers"""
        msg = json.dumps({
            'type': 'broadcast',
            'username': self.username,
            'ip': self.local_ip,
            'message': message
        })
        self.udp_sock.sendto(msg.encode(), ('<broadcast>', self.port))
        timestamp = datetime.now().strftime("%H:%M:%S")
        print(f"{colorize('┌─', Color.BRIGHT_BLACK)}[{colorize(timestamp, Color.BRIGHT_BLUE)}] {colorize('@all', Color.BRIGHT_YELLOW, Color.BOLD)}")
        print(f"{colorize('│', Color.BRIGHT_BLACK)} {colorize('You', Color.BRIGHT_GREEN, Color.BOLD)}: {message}")
        print(f"{colorize('└─', Color.BRIGHT_BLACK)}")
    
    def send_dm(self, target_username, message):
        """Send direct message to a specific user"""
        # Find target by username (may have multiple with same name)
        matches = []
        for user_id, info in self.peers.items():
            if info['username'] == target_username:
                matches.append(user_id)
        
        if not matches:
            self.print_error(f"User '{target_username}' not found")
            return
        
        if len(matches) > 1:
            self.print_warning(f"Multiple users named '{target_username}' found:")
            for user_id in matches:
                info = self.peers[user_id]
                print(f"  • {colorize(user_id, get_username_color(info['username']))}")
            print(f"\n{colorize('Use format:', Color.BRIGHT_YELLOW)} @username@ip <message>")
            return
        
        target_user_id = matches[0]
        target_ip = self.peers[target_user_id]['ip']
        
        self._send_dm_to_ip(target_ip, target_username, message)
    
    def send_dm_by_id(self, user_id, message):
        """Send DM using full user_id (username@ip)"""
        if user_id not in self.peers:
            self.print_error(f"User ID '{user_id}' not found")
            return
        
        target_ip = self.peers[user_id]['ip']
        target_username = self.peers[user_id]['username']
        self._send_dm_to_ip(target_ip, target_username, message)
    
    def _send_dm_to_ip(self, target_ip, target_username, message):
        """Internal method to send DM to an IP"""
        try:
            tcp_client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            tcp_client.settimeout(3)
            tcp_client.connect((target_ip, self.port + 1))
            
            msg = json.dumps({
                'type': 'dm',
                'username': self.username,
                'ip': self.local_ip,
                'message': message
            })
            tcp_client.send(msg.encode())
            tcp_client.close()
            
            timestamp = datetime.now().strftime("%H:%M:%S")
            print(f"{colorize('┌─', Color.BRIGHT_CYAN)}[{colorize(timestamp, Color.BRIGHT_BLUE)}] {colorize('📤 DM', Color.BRIGHT_CYAN, Color.BOLD)}")
            print(f"{colorize('│', Color.BRIGHT_CYAN)} {colorize('To:', Color.BRIGHT_WHITE)} {colorize(target_username, get_username_color(target_username), Color.BOLD)} {colorize(f'({target_ip})', Color.DIM)}")
            print(f"{colorize('│', Color.BRIGHT_CYAN)} {message}")
            print(f"{colorize('└─', Color.BRIGHT_CYAN)}")
        except Exception as e:
            self.print_error(f"Failed to send message to {target_username}: {e}")
    
    def list_users(self):
        """List all online users"""
        if not self.peers:
            print(f"\n{colorize('No other users online', Color.YELLOW)}\n")
        else:
            print(f"\n{colorize('════════════════════ ONLINE USERS ════════════════════', Color.BRIGHT_CYAN, Color.BOLD)}")
            for user_id, info in self.peers.items():
                username = info['username']
                ip = info['ip']
                marker = f" {colorize('← DM ACTIVE', Color.BRIGHT_GREEN, Color.BOLD)}" if user_id == self.active_dm else ""
                
                # Check for duplicates
                duplicate_count = sum(1 for u, i in self.peers.items() if i['username'] == username)
                duplicate_marker = f" {colorize('⚠ DUPLICATE', Color.BRIGHT_YELLOW, Color.BOLD)}" if duplicate_count > 1 else ""
                
                print(f"{colorize('', Color.BRIGHT_CYAN, Color.BOLD)} {colorize('●', Color.BRIGHT_GREEN)} {colorize(username, get_username_color(username), Color.BOLD)} {colorize(f'({ip})', Color.DIM)}{marker}{duplicate_marker}")
            print(f"{colorize('══════════════════════════════════════════════════════', Color.BRIGHT_CYAN, Color.BOLD)}\n")
    
    def get_prompt(self):
        """Get the input prompt"""
        if self.active_dm:
            username = self.peers[self.active_dm]['username']
            return f"{colorize('[@' + username + ']', Color.BRIGHT_MAGENTA, Color.BOLD)} {colorize('>', Color.BRIGHT_CYAN)} "
        return f"{colorize('>', Color.BRIGHT_CYAN)} "
    
    def print_help(self):
        """Print help message"""
        help_text = f"""
{colorize('╔══════════════════════ COMMANDS ══════════════════════', Color.BRIGHT_YELLOW, Color.BOLD)}
{colorize('║', Color.BRIGHT_YELLOW, Color.BOLD)} {colorize('Messaging:', Color.BRIGHT_WHITE, Color.BOLD)}                                          {colorize('', Color.BRIGHT_YELLOW, Color.BOLD)}
{colorize('║', Color.BRIGHT_YELLOW, Color.BOLD)}   {colorize('@<username> <msg>', Color.BRIGHT_CYAN)}  Send DM to user             {colorize('', Color.BRIGHT_YELLOW, Color.BOLD)}
{colorize('║', Color.BRIGHT_YELLOW, Color.BOLD)}   {colorize('@<username>', Color.BRIGHT_CYAN)}         Set active DM mode          {colorize('', Color.BRIGHT_YELLOW, Color.BOLD)}
{colorize('║', Color.BRIGHT_YELLOW, Color.BOLD)}   {colorize('@all <message>', Color.BRIGHT_CYAN)}      Broadcast to all            {colorize('', Color.BRIGHT_YELLOW, Color.BOLD)}
{colorize('║', Color.BRIGHT_YELLOW, Color.BOLD)}   {colorize('text', Color.BRIGHT_CYAN)}                Broadcast (or DM if active) {colorize('', Color.BRIGHT_YELLOW, Color.BOLD)}
{colorize('║', Color.BRIGHT_YELLOW, Color.BOLD)}                                                      {colorize('', Color.BRIGHT_YELLOW, Color.BOLD)}
{colorize('║', Color.BRIGHT_YELLOW, Color.BOLD)} {colorize('Commands:', Color.BRIGHT_WHITE, Color.BOLD)}                                          {colorize('', Color.BRIGHT_YELLOW, Color.BOLD)}
{colorize('║', Color.BRIGHT_YELLOW, Color.BOLD)}   {colorize('/users', Color.BRIGHT_CYAN)} or {colorize('/list', Color.BRIGHT_CYAN)}    List online users           {colorize('', Color.BRIGHT_YELLOW, Color.BOLD)}
{colorize('║', Color.BRIGHT_YELLOW, Color.BOLD)}   {colorize('/clear', Color.BRIGHT_CYAN)}              Clear active DM             {colorize('', Color.BRIGHT_YELLOW, Color.BOLD)}
{colorize('║', Color.BRIGHT_YELLOW, Color.BOLD)}   {colorize('/help', Color.BRIGHT_CYAN)}               Show this help              {colorize('', Color.BRIGHT_YELLOW, Color.BOLD)}
{colorize('║', Color.BRIGHT_YELLOW, Color.BOLD)}   {colorize('/quit', Color.BRIGHT_CYAN)}               Exit application            {colorize('', Color.BRIGHT_YELLOW, Color.BOLD)}
{colorize('║', Color.BRIGHT_YELLOW, Color.BOLD)}                                                      {colorize('', Color.BRIGHT_YELLOW, Color.BOLD)}
{colorize('║', Color.BRIGHT_YELLOW, Color.BOLD)} {colorize('Note:', Color.BRIGHT_RED, Color.BOLD)} If duplicate usernames exist, use          {colorize('', Color.BRIGHT_YELLOW, Color.BOLD)}
{colorize('║', Color.BRIGHT_YELLOW, Color.BOLD)}       {colorize('@username@ip', Color.BRIGHT_CYAN)} format for targeting         {colorize('', Color.BRIGHT_YELLOW, Color.BOLD)}
{colorize('╚══════════════════════════════════════════════════════', Color.BRIGHT_YELLOW, Color.BOLD)}
"""
        print(help_text)
    
    def print_system(self, message, msg_type="info"):
        """Print system message"""
        icon = "ℹ"
        color = Color.BRIGHT_BLUE
        
        if msg_type == "join":
            icon = "+"
            color = Color.BRIGHT_GREEN
        elif msg_type == "leave":
            icon = "-"
            color = Color.BRIGHT_RED
        
        print(f"\n{colorize(f'[{icon}]', color, Color.BOLD)} {message}")
        print(f"{self.get_prompt()}", end='', flush=True)
    
    def print_error(self, message):
        """Print error message"""
        print(f"\n{colorize('╔══════════════════════ ERROR ══════════════════════╗', Color.BRIGHT_RED, Color.BOLD)}")
        print(f"{colorize('║', Color.BRIGHT_RED, Color.BOLD)} {colorize('✗', Color.BRIGHT_RED, Color.BOLD)} {message}")
        print(f"{colorize('╚═══════════════════════════════════════════════════╝', Color.BRIGHT_RED, Color.BOLD)}")
    
    def print_warning(self, message):
        """Print warning message"""
        print(f"\n{colorize('╔═════════════════════ WARNING ═════════════════════╗', Color.BRIGHT_YELLOW, Color.BOLD)}")
        for line in message.split('\n'):
            print(f"{colorize('║', Color.BRIGHT_YELLOW, Color.BOLD)} {colorize('⚠', Color.BRIGHT_YELLOW, Color.BOLD)} {line}")
        print(f"{colorize('╚═══════════════════════════════════════════════════╝', Color.BRIGHT_YELLOW, Color.BOLD)}")
    
    def input_loop(self):
        """Main input loop"""
        while self.running:
            try:
                user_input = input(self.get_prompt()).strip()
                
                if not user_input:
                    continue
                
                # Commands
                if user_input.startswith('/'):
                    cmd = user_input[1:].lower()
                    if cmd == 'quit' or cmd == 'exit':
                        self.running = False
                        print(f"\n{colorize('👋 Goodbye!', Color.BRIGHT_MAGENTA, Color.BOLD)}\n")
                        break
                    elif cmd == 'users' or cmd == 'list':
                        self.list_users()
                    elif cmd == 'help':
                        self.print_help()
                    elif cmd == 'clear':
                        if self.active_dm:
                            username = self.peers[self.active_dm]['username']
                            print(f"\n{colorize(f'✓ Cleared DM with {username}', Color.BRIGHT_GREEN)}\n")
                            self.active_dm = None
                        else:
                            print(f"\n{colorize('No active DM to clear', Color.YELLOW)}\n")
                    else:
                        self.print_error(f"Unknown command: /{cmd}")
                
                # @mentions
                elif user_input.startswith('@'):
                    parts = user_input[1:].split(None, 1)
                    if not parts:
                        continue
                    
                    target = parts[0]
                    message = parts[1] if len(parts) > 1 else None
                    
                    if target == 'all':
                        if message:
                            self.send_broadcast(message)
                        else:
                            self.print_error("Usage: @all <message>")
                    else:
                        # Check if target is username@ip format
                        if '@' in target and '.' in target:
                            # Full user_id format
                            if message:
                                self.send_dm_by_id(target, message)
                            else:
                                # Set active DM by user_id
                                if target in self.peers:
                                    self.active_dm = target
                                    username = self.peers[target]['username']
                                    print(f"\n{colorize(f'✓ Active DM set to {username} ({target})', Color.BRIGHT_GREEN)}\n")
                                else:
                                    self.print_error(f"User ID '{target}' not found")
                        else:
                            # Just username
                            if message:
                                self.send_dm(target, message)
                            else:
                                # Set active DM by username
                                matches = [uid for uid, info in self.peers.items() if info['username'] == target]
                                if len(matches) == 1:
                                    self.active_dm = matches[0]
                                    print(f"\n{colorize(f'✓ Active DM set to {target}', Color.BRIGHT_GREEN)}\n")
                                elif len(matches) > 1:
                                    self.print_warning(f"Multiple users named '{target}'. Use @username@ip format:")
                                    for user_id in matches:
                                        info = self.peers[user_id]
                                        print(f"  • {colorize(user_id, get_username_color(info['username']))}")
                                else:
                                    self.print_error(f"User '{target}' not found")
                
                # Regular message
                else:
                    if self.active_dm:
                        username = self.peers[self.active_dm]['username']
                        ip = self.peers[self.active_dm]['ip']
                        self._send_dm_to_ip(ip, username, user_input)
                    else:
                        self.send_broadcast(user_input)
                        
            except KeyboardInterrupt:
                self.running = False
                print(f"\n{colorize('👋 Goodbye!', Color.BRIGHT_MAGENTA, Color.BOLD)}\n")
                break
            except EOFError:
                self.running = False
                break
            except Exception as e:
                self.print_error(f"Unexpected error: {e}")
    
    def stop(self):
        """Clean shutdown"""
        self.running = False
        try:
            self.udp_sock.close()
            self.tcp_sock.close()
        except:
            pass

def main():
    if len(sys.argv) > 1:
        username = sys.argv[1]
    else:
        print(f"{colorize('══════════════════════════════════════', Color.BRIGHT_CYAN, Color.BOLD)}")
        print(f"{colorize('', Color.BRIGHT_CYAN, Color.BOLD)}  {colorize('LOCALCHAT - Network Chat Setup', Color.BRIGHT_MAGENTA, Color.BOLD)}  {colorize('', Color.BRIGHT_CYAN, Color.BOLD)}")
        print(f"{colorize('══════════════════════════════════════', Color.BRIGHT_CYAN, Color.BOLD)}")
        username = input(f"{colorize('Enter your username:', Color.BRIGHT_YELLOW)} ").strip()
        if not username:
            print(f"{colorize('✗ Username cannot be empty', Color.BRIGHT_RED)}")
            return
    
    chat = LocalChat()
    try:
        chat.start(username)
    except KeyboardInterrupt:
        print(f"\n{colorize('Shutting down...', Color.BRIGHT_RED)}")
    finally:
        chat.stop()

if __name__ == "__main__":
    main()
