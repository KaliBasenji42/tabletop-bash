# Tabletop Bash - Client
# Copyright (C) 2026 KaliBasenji42

# This program is free software; you can redistribute it and/or modify it under the terms of the GNU General Public License as published by the Free Software Foundation; version 2 of the License.

# This program is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the GNU General Public License for more details.

# You should have received a copy of the GNU General Public License along with this program; if not, write to the Free Software Foundation, Inc., 51 Franklin Street, Fifth Floor, Boston, MA 02110-1301 USA.

# License: ../LICENSE.md
# GPL v2: https://www.gnu.org/licenses/old-licenses/gpl-2.0.en.html
# KaliBasenji42's Github: https://github.com/KaliBasenji42

### Imports ###

import curses
import os
import time
import datetime
import random
import getpass
import hashlib
import socket
import threading
import queue
import json
import logging

logging.basicConfig(
  level=logging.DEBUG,
  format='%(asctime)s | %(filename)s:%(lineno)s | %(levelname)s: %(message)s',
  filename='app.log'
)
logging.debug('New Run')

### Variables ###

# Files

configPath = 'config.json' # Path to config file

customRendering = {} # Custom rendering dictionary

stampData = [] # Stamp color information from config
stampMenu = None # Menu for stamps

# Server

networkTimeout = 1 # Network Timeout time in seconds

host = '127.0.0.1' # Host IP
port = 65432 # Host Port

pin = '' # PIN
pinFailed = False # Wether the PIN failed

clientName = '' # Player name

message = '' # Chat message to send
chatLog = [] # 2D array of strings, containing the chat log
# Note: Sent as json string

# Render

enableCharWhitelist = False # Wether to enable Character Whitelist
charWhitelist = [] # Whitelist of characters that can be rendered
baseChar = '?' # Character to render if one is not in whitelist

# Control

spf = 1/20 # Second per Frames
tick = 0 # Time ticker
run = True # Run Main Loop
frameTime = time.time() # Time frame started for spf

selected = (0, 0) # Selected cell (y, x)

termSize = (0, 0) # Terminal dimensions (Lines/Height, Columns/Width)
screenWidth = 0 # Screen width, defined after window objects
screenHeight = 0 # Screen height

termTooSmall = True # Wether the terminal is too small

mode = 0 # 0 = Normal/Table, 1 = Inventory, 2 = Help

keyMap = {} # Key input mapping

helpText = [ # Default help text array
  'Default: There was an error if you see this',
  'wasd: Move/Navigate',
  'WASD: Move 5X faster (for table)',
  'e: Select',
  'x: Cancel',
  'q: Main Menu/Quit',
  'h: Help',
  't: Chat (enter nothing to cancel)',
  'b: Buzzer',
  'u: Change username',
  'p: paint',
  '',
  'Press Cancel key to exit'
]
# Game

tableLook = {
  'objects': [], # 2D Array of objects faces on the table
  'color': [] # 2D Array of the color of the table
} # Sent from server, updated in thread

inventoryState = [] # 3D Array of objects in inventory

defaultRender = {} # Default rendering dictionary

### Functions ###

# Basic

def strToPosInt(string): # Converts string to positive integer, returns 0 if no number, ignores non-numeric characters
  
  numStr = ''
  
  for i in range(len(string)):
    if string[i].isnumeric(): numStr = numStr + string[i]
  
  if len(numStr) == 0: return 0
  
  else: return int(numStr)
  

def hasNumerics(string): # Returns wether a string has numeric characters
  
  for char in string:
    if char.isnumeric(): return True
  
  return False
  

# File

def readConfig(): # Read config file
  
  # Variables
  
  global customRendering
  
  global spf
  global enableCharWhitelist
  global charWhitelist
  global baseChar
  
  global keyMap
  global helpText
  
  global stampData
  global stampMenu
  global menus
  
  # Read Files
  
  with open(configPath, 'r') as file: data = json.loads(file.read())
  
  # Set logging level
  
  try: logging.basicConfig.level = data['loggingLevel']
  except: logging.exception('Could not set logging level in config')
  
  # Set variables
  
  spf = 1 / data['fps']  
  enableCharWhitelist = data['enableCharWhitelist']
  charWhitelist = data['charWhitelist']
  baseChar = data['baseChar']
  keyMap = data['keyMap']
  
  # Custom Rendering
  
  for path in data['customRendering']: # Each path
    
    try:
      
      with open(path, 'r') as file: # Read file
        
        fileJson = json.loads(file.read()) # Complete JSON object of file
        
        for key in fileJson: # Each JSON object key
          
          try: # Try
            
            customRendering[key] = fileJson[key] # Set
            
          
          except: pass # Skip if error
          
        
      
    
    except: # Error
      logging.exception('File Read Error (Custom Rendering)') # Logging
    
  
  logging.debug('Custom Rendering:\n' + str(customRendering))
  
  # Key Map
  
  flipped = {} # Flipped dictionary
  
  for key, value in keyMap.items():
    
    # Length error
    
    if len(value) != 1:
      logging.warning('Key Map: "' + key + '": "' + value + '" is not a single character')
    
    # Numeric conflict
    
    if value.isnumeric():
      logging.warning('Key Map: "' + key + '": "' + value + '" is numeric, and may conflict with menu selection')
    
    # Flipped mapping
    
    if value not in flipped:
      flipped[value] = [key]
    else:
      flipped[value].append(key)
      logging.warning('Key Map: ' + str(flipped[value]) + ' are all set to "' + value + '"')
    
  
  helpText = [ # Generate help text array
    keyMap['up'] + keyMap['left'] + keyMap['down'] + keyMap['right'] + 
    ': Move/Navigate',
    keyMap['upFast'] + keyMap['leftFast'] + keyMap['downFast'] + keyMap['rightFast'] + 
    ': Move 5X faster (for table)',
    keyMap['select'] + ': Select',
    keyMap['cancel'] + ': Cancel',
    keyMap['quit'] + ': Main Menu/Quit',
    keyMap['help'] + ': Help',
    keyMap['chat'] + ': Chat (enter nothing to cancel)',
    keyMap['buzzer'] + ': Buzzer',
    keyMap['changeUN'] + ': Change username',
    keyMap['paint'] + ': paint',
    '',
    'Press "' + keyMap['cancel'] + '" to exit'
  ]
  
  # Stamps
  
  stampOptions = [] # List of stamp options for menu
  stampDetails = [] # List of stamp details for menu
  
  for stamp in data['stamps']:
    
    try: # Try to set data
      
      stamp['option'] # Call all needed,
      stamp['details'] # to invoke error before adding,
      stamp['color'] # if there is an error
      
      stampOptions.append(stamp['option'])
      stampDetails.append(stamp['details'])
      stampData.append(stamp['color'])
      
    except: # Error
      
      stampOptions.append('ERROR!')
      stampDetails.append('Failed to load stamp from config')
      stampData.append([])
      
      logging.exception('Failed to Load Stamp from Config')
      
    
  
  stampMenu = menu(stampOptions, stampDetails)
  menus.append(stampMenu)
  

# Network

def processMessage(message): # Processes network messages and updates game state
  
  # Variables
  
  global chatLog
  global defaultRender
  global tableLook
  
  # Chat
  
  if message.startswith('chat:'): # If chat
    
    chatLog = json.loads(message[5:]) # Load json
    
  
  # Default Rendering
  
  elif message.startswith('defaultRender:'): # If default render
    
    defaultRender = json.loads(message[14:]) # Load json
    
  
  # Table Look
  
  elif message.startswith('tableLook:'): # If table look
    
    tableLook = json.loads(message[10:]) # Load json
    
  

# Input

def compareKey(key, target): 
  # Compares key number to target input key/value
  
  try:
    
    return key == ord(keyMap[target][0])
    
  except:
    
    if key != -1: # Key was pressed
      logging.exception('Could not Compare for Target: ' + str(target)) # Log error
    
  
  return False # Base
  

# Output

def addstr(stdscr, y, x, string, attr = 0):
  
  # Global Variables
  
  global enableCharWhitelist
  global charWhitelist
  global baseChar
  
  # Variables
  
  outStr = '' # Validated string
  
  # Main If
  
  if enableCharWhitelist: # If Character Whitelist Enabled
    
    for char in string: # Each character
      
      if char in charWhitelist: # If valid...
        outStr += char # ...add
      
      else: # Else...
        outStr += baseChar # ...add baseChar
      
    
  
  else: # Else, not enabled
    outStr = string # Input string
  
  # Out
  
  stdscr.addstr(
    y, x,
    outStr, attr
  )
  

def render(stdscr): # Render screen
  
  # Global Variables
  
  global selected
  global mode
  global helpText
  
  stdscr.clear() # Clear
  
  ### Backgrounds ###
  
  for window in windows:
    window.renderBackground(stdscr)
  
  ### Menus ###
  
  for menu in menus: # For each menu
    
    if menu.active: # If active
      menu.render(stdscr) # Render
    
  
  ### Help ###
  
  if mode == 2: # If help mode
    
    rowNum = 0 # Row iterator
    
    for row in helpText: # Each text row
      
      addstr( # Output row
        stdscr,
        contextWindow.y + 1 + rowNum,
        contextWindow.x + 1,
        row
      )
      
      rowNum += 1 # Iterate row
      
    
  
  ### Chat ###
  
  global chatLog
  
  chatArr = [] # Array for chat rendering
  
  prevLog = ['','',''] # Previous log
  
  for log in chatLog: # Each log
    
    if log[2] == 'conn' or log[2] == 'buzz': # Type is connection or buzzer
      chatArr.append(log) # Append normally
    
    elif log[2] == 'msg': # Type is message
      
      if prevLog[2] != 'msg' or prevLog[0] != log[0]: # Only add header if:
        # Previous was not a message, or different sender/UN
        chatArr.append([log[0], '', 'msgHead']) # Message/UN header
      
      chatArr.append(['', log[1], 'msgCont']) # Message content
      
    
    prevLog = log # Set previous log
    
  
  while len(chatArr) > chatWindow.height - 3: # While too long
    chatArr.pop(0) # Remove oldest
  
  for i in range(len(chatArr)): # Each line
    
    # Username
    
    UN = chatArr[i][0][:chatWindow.width - (len(chatArr[i][1]) + 6)] # Username
    lenUN = len(UN) # Username length
    
    # Render UN?
    
    if chatArr[i][2] == 'msgCont': # Type is message content (no UN)
      
      addstr( # '>'
        stdscr,
        chatWindow.y + i + 1, chatWindow.x + 1,
        '>', curses.color_pair(15) # Cyan
      )
      
      addstr( # Content
        stdscr,
        chatWindow.y + i + 1, chatWindow.x + 3,
        chatArr[i][1]
      )
      
    
    else: # Not message content (render UN)
      
      addstr(
        stdscr, chatWindow.y + i + 1, chatWindow.x + 1, '['
      ) # UN '['
      addstr( # UN
        stdscr,
        chatWindow.y + i + 1, chatWindow.x + 2, 
        UN, curses.color_pair(11) # Green
      )
      addstr(
        stdscr, chatWindow.y + i + 1, chatWindow.x + lenUN + 2, ']:'
      ) # UN ']'
      
    
    # Message content that is not a message
    
    if chatArr[i][2] == 'conn': # Type is connection
      
      if chatArr[i][1] == 'Joined': # Join message
        
        addstr(
          stdscr,
          chatWindow.y + i + 1, chatWindow.x + lenUN + 5,
          chatArr[i][1], curses.color_pair(13) # Blue
        )
        
      
      elif chatArr[i][1] == 'Left': # Left message
        
        addstr(
          stdscr,
          chatWindow.y + i + 1, chatWindow.x + lenUN + 5,
          chatArr[i][1], curses.color_pair(12) # Yellow
        )
        
      
      elif chatArr[i][1] == 'Changed UN': # Changed username
        
        addstr(
          stdscr,
          chatWindow.y + i + 1, chatWindow.x + lenUN + 5,
          chatArr[i][1], curses.color_pair(14) # Magenta
        )
        
      
    
    elif chatArr[i][2] == 'buzz': # Type is buzzer
      
      addstr(
        stdscr,
        chatWindow.y + i + 1, chatWindow.x + lenUN + 5,
        chatArr[i][1], curses.color_pair(10) # Red
      )
      
    
  
  ### Context ###
  
  
  
  ### Table ###
  '''
  # Item
  
  for y in range(len(tableLook['objects'])):
    
    for x in range(len(tableLook['objects'][y])):
      
      color = tableLook['color'][y][x]
      
      stdscr.chgat(
        y + tableWindow.y + 1, x + tableWindow.x + 1, 
        1, curses.color_pair(color + 16)
      ) # Set BG color
      
    
  
  # Color
  
  for y in range(len(tableLook['color'])):
    
    for x in range(len(tableLook['color'][y])):
      
      color = tableLook['color'][y][x]
      
      stdscr.chgat(
        y + tableWindow.y + 1, x + tableWindow.x + 1, 
        1, curses.color_pair(color + 16)
      ) # Set BG color
      
    
  '''
  for y in range(len(tableLook['color'])):
    
    for x in range(len(tableLook['color'][y])):
      
      color = tableLook['color'][y][x]
      
      stdscr.chgat(
        y + tableWindow.y + 1, x + tableWindow.x + 1, 
        1, curses.color_pair(color + 16)
      ) # Set BG color
      
    
  
  # Highlight selected cell
  
  stdscr.chgat(
    selected[0] + tableWindow.y + 1, selected[1] + tableWindow.x + 1, 
    1, curses.A_REVERSE
  )
  
  ### Refresh ###
  
  stdscr.refresh() # Refresh
  

### Classes ###

# Graphics

class window:
  
  def __init__(self, x, y, width, height, title):
    
    # Variables
    
    self.x = x
    self.y = y
    self.width = width
    self.height = height
    self.title = title[:width-2]
    
  
  def generateBackground(self): # Generate background array, set to self
    
    background = [] # Background array (each line)
    row = '' # Temp row string
    
    row = '╭' + self.title # Title
    
    for i in range(self.width - len(self.title) - 2): # Top border
      row = row + '─'
    
    row = row + '╮' # End top border
    
    background.append(row) # Add row
    row = ''
    
    for i in range(self.height - 2): # Each empty row
      
      row = row + '│' # Left border
      
      for j in range(self.width - 2): # Each empty column
        row = row + ' '
      
      row = row + '│' # Right border
      
      background.append(row) # Add row
      row = ''
      
    
    row = row + '╰' # Start bottom border
    
    for i in range(self.width - 2): # Bottom border
      row = row + '─'
    
    row = row + '╯' # End bottom border
    
    background.append(row) # Add row
    row = ''
    
    self.background = background # Set to self
    
    #logging.debug(self.title + 'Background:\n' + str(background)) # Logging
    
  
  def renderBackground(self, stdscr):
    
    rowNum = 0 # Row iterator
    
    for row in self.background: # For each row
      stdscr.addstr( # Add string
        self.y + rowNum, self.x,
        row, curses.color_pair(9) # Grey
      ) 
      rowNum += 1 # Iterate
    
  

tableWindow = window(0, 0, 64, 32, '┐Table┌')
chatWindow = window(64, 0, 64, 16, '┐Chat┌')
contextWindow = window(64, 16, 64, 16, '┐Context/Inventory┌')

windows = [tableWindow, chatWindow, contextWindow] # List to iterate

for window in windows: # Each window
  
  window.generateBackground() # Generate backgrounds
  
  screenWidth = max(screenWidth, window.x + window.width) # Screen width
  screenHeight = max(screenHeight, window.y + window.height) # Screen height
  

class menu:
  
  def __init__(self, options, optionDetails):
    
    # Variables
    
    self.active = False # Wether the menu is up/active
    self.options = options # Menu options
    self.optionDetails = optionDetails # Option details
    self.pos = 0 # Hovering option position
    
  
  def key(self, key): # Process key press
    
    if key == -1: return -1 # Skip if no keypress
    
    # Number Shortcut
    
    keyNum = 0 # Key translated to number press
    
    try: keyNum = strToPosInt(chr(key)) # Try to convert
    except: pass # Otherwise, base case of 0
    
    if key == ord('0'): keyNum = 10 # 0 is 10
    
    if keyNum > 0 and keyNum <= len(self.options): # Within option range
      self.active = False # Close
      self.pos = 0 # Reset Pos
      return keyNum - 1 # Returned selected
    
    # Selection
    
    elif compareKey(key, 'select'): # Select
      self.active = False # Close
      out = self.pos # Temp value to return
      self.pos = 0 # Reset Pos
      return out # Return selected
    
    elif compareKey(key, 'cancel'): # Cancel
      self.pos = 0 # Reset Pos
      self.active = False # Close
    
    
    # Movement
    
    elif compareKey(key, 'up'): # Up
      self.pos += -1
    elif compareKey(key, 'down'): # Down
      self.pos += 1
    
    self.pos = max(0, self.pos) # Clamp >= 0
    self.pos = min(len(self.options) - 1, self.pos) # Clamp < options
    
    return -1 # Base Case
    
  
  def render(self, stdscr, msg=''): # Render on context
    
    for i in range(min(len(self.options), contextWindow.height - 3)):
      # Each option, within contextWindow height
      
      scroll = 0 # Scroll amount
      if self.pos + 1 >= contextWindow.height - 3: # If out of range...
        scroll = self.pos - (contextWindow.height - 3) + 1
      
      option = (str(i+1+scroll) + '. ' + self.options[i+scroll])[:contextWindow.width - 2]
      # Option string
      
      addstr( # Render
        stdscr,
        contextWindow.y + 1 + i, contextWindow.x + 1,
        option
      )
      
      if i == self.pos - scroll: # If selected
        
        stdscr.chgat( # Highlight
          contextWindow.y + 1 + i, contextWindow.x + 1,
          len(option), curses.A_REVERSE
        )
        
        try: addstr( # Description
          stdscr,
          contextWindow.y + contextWindow.height - 2, contextWindow.x + 1,
          self.optionDetails[i+scroll][:contextWindow.width - 2]
        )
        except: pass # Do nothing if error
        
      
    
  

mainMenu = menu(
  [
    'Quit',
    'Inventory',
    'Toy Box',
    'Paint',
    'Paint Stamps'
  ],
  [
    'Quit game',
    'Scroll through inventory',
    'Add items to inventory',
    'Color part of the table',
    'Predefined stamps that paint a section of the table'
  ]
)

tableMenu = menu( # Menu for items on table
  [
    'Place',
    'Grab',
    'Move',
    'Grab Stack',
    'Grab Each',
    'Move Stack',
    'Shuffle',
    'Roll'
  ],
  [
    'Place item from inventory. Places on top if stack',
    'Add item to inventory. "f" to flip. Grabs top if stack',
    'Moves item. "f" to flip. Top if stack',
    'Add entire stack to inventory',
    'Grab each card from stack (separately)',
    'Move entire stack',
    'Shuffle stack',
    'Roll item'
  ]
)

inventoryMenu = menu( # Menu for items in inventory
  [
    'Place',
    'Shuffle',
    'Roll'
  ],
  [
    'Place item from inventory. "f" to flip. Places on top if stack',
    'Shuffle stack',
    'Roll item'
  ]
)

paintMenu = menu( # Menu for painting
  [
    'Erase',
    'Red',
    'Green',
    'Yellow',
    'Blue',
    'Magenta',
    'Cyan',
    'White',
    'Bright Colors',
    'Stamps',
  ],
  [
    'Paint black',
    'Paint red',
    'Paint green',
    'Paint yellow',
    'Paint blue',
    'Paint magenta',
    'Paint cyan',
    'Paint white',
    'Open Bright Colors menu',
    'Open Stamp menu'
  ]
)

paintMenuBright = menu( # Menu for painting bright colors
  [
    'Bright Black',
    'Bright Red',
    'Bright Green',
    'Bright Yellow',
    'Bright Blue',
    'Bright Magenta',
    'Bright Cyan',
    'Bright White'
  ],
  [
    'Paint bright black (grey)',
    'Paint bright red',
    'Paint bright green',
    'Paint bright yellow',
    'Paint bright blue',
    'Paint bright magenta',
    'Paint bright cyan',
    'Paint bright white'
  ]
)

menus = [
  mainMenu, tableMenu, inventoryMenu, 
  paintMenu, paintMenuBright
] # List of all menus
# Stamp menu added in readConfig

# Network

class server:
  
  def __init__(self, host, port, clientName):
    
    # Variables
    
    self.run = True # Loop control
    self.disconnect = False # Wether its connected
    
    self.name = clientName # Player name
    
    self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM) # Socket client
    self.host = host # Host IP
    self.port = port # Port
    self.addr = (self.host, self.port) # Full address
    
    # Connect
    
    self.sock.connect(self.addr) # Connect
    self.sock.settimeout(networkTimeout) # Timeout
    
    # PIN
    
    nonce = self.sock.recv(2048) # Receive nonce
    pinResp = hashlib.sha256(pin.encode() + nonce).hexdigest() # Response
    # Hashed pin + nonce
    self.sock.sendall(pinResp.encode()) # Send response
    
    # Initial Message
    
    self.send(('join:' + self.name))
    
    # Thread
    
    self.queue = queue.Queue() # Queue to ensure all messages received
    self.buffer = '' # Buffer to ensure message whole-ness
    
    self.thread = threading.Thread(target = self.recv, daemon = True)
    self.thread.start()
    
  
  def send(self, message): # Send to server
    
    logging.debug('Sending:\n' + message) # Logging
    
    try:
      
      self.sock.sendall((message + '\n').encode())
      
    except Exception:
      
      self.disconnect = True # Disconnect
      self.run = False
      
      logging.exception('Send Error')
      
    
  
  def recv(self): # Receive from server
    
    while self.run:
      
      try:
        
        # Get data
        
        data = self.sock.recv(2048)
        
        # Disconnect
        
        if not data:
          
          self.disconnect = True
          
          logging.info('Disconnected from server: No data/clean') # Logging
          
          break # Break
          
        
        # PIN Fail
        
        if data.decode().find('PIN Failed') > -1:
          
          global pinFailed
          pinFailed = True
          
          self.disconnect = True # Disconnect
          
          logging.debug('PIN Failed') # Logging
          
          break # Break
          
        
        # Set Queue
        
        self.buffer += data.decode()
        
        while '\n' in self.buffer: # While data not a complete message
          
          message, self.buffer = self.buffer.split('\n', 1) # Split on message end
          
          self.queue.put(message) # Push to queue
          
          logging.debug('Message from server:\n' + message) # Logging
          logging.debug('Queue Size: ' + str(self.queue.qsize())) # Logging
          
        
      except socket.timeout:
        
        pass # Ignore if timed out
        
      except Exception as e:
        
        self.disconnect = True
        
        logging.debug('Disconnected from server') # Logging
        
        break # Break if shutdown
        
      
    
  
  def close(self): # Close connection
    
    self.run = False # Stop recv loop
    
    self.sock.close() # Close
    
    if self.thread.is_alive(): # If alive
      self.thread.join() # End thread
    
    logging.debug('Closed server') # Logging
    
  

### Pre-Loop ###

# Title

title = """
███▀███▀███▀▛▀▀▀███ ═⍐═ ╔⍐╗ ╔═╗   ┬─╮ ╭─╮ ╭─╴ ╷ ╷
 █  ▙▄▟ ▙▄▟ ▌   ▙▄▄  ║  ⍐ ⍐ ⍐═╝   ├─┤ ├─┤ ╰─╮ ├─┤
 █  ▌ ▐ ▙▄▟ ▙▄▄ ▙▄▄  ║  ╚⍐╝ ║     ┴─╯ ╵ ╵ ╶─╯ ╵ ╵

<===### Client ###===>

Copyright (C) 2026 KaliBasenji42
Tabletop Bash comes with ABSOLUTELY NO WARRANTY.
This is free software, and you are welcome to redistribute it under certain conditions.

License: ../LICENSE.md
GPL v2: https://www.gnu.org/licenses/old-licenses/gpl-2.0.en.html
KaliBasenji42's Github: https://github.com/KaliBasenji42

NOTE: Press 'h' (or configured) for help menu once connected
"""

print(title)

# Read Files

try:
  
  readConfig()
  
except Exception as e:
  
  logging.exception('File Read Error') # Logging
  
  print('\033[97;41mFile Read Error\033[0m\n' + str(e)) # Error message
  
  quit() # Quit
  

# Server

host = input('Connect to Host:\n\nHost IP: ') # Inputs
port = strToPosInt(input('Port: '))
pin = getpass.getpass('PIN (empty if none): ')
clientName = input('Username: ')
print()

try:
  
  print('Connecting...\n') # Loading message
  
  clientServer = server(host, port, clientName) # Try making server
  
  print('Connected!\n') # Completion message
  
except Exception as e:
  
  logging.exception('Connection Error') # Logging
  
  print('\033[97;41mConnection Error\033[0m\n' + str(e)) # Error message
  
  quit() # Quit
  

### Main Loop ###

def main(stdscr): 
  
  # Terminal Setup
  
  curses.curs_set(0) # Hide cursor
  stdscr.nodelay(True) # Non-blocking input
  stdscr.keypad(True) # Enable arrow keys
  curses.noecho() # Don't echo input
  curses.cbreak() # Auto enter input
  curses.start_color() # Allow colors
  curses.use_default_colors() 
  
  # Colors
  
  for i in range(16): # Base 4-bit colors - foreground
    curses.init_pair(i+1, i, -1)
  
  for i in range(16): # Base 4-bit colors - background
    curses.init_pair(i+1+16, -1, i)
  
  # Global Variables
  
  global run
  global tick
  global spf
  global frameTime
  global selected
  global message
  global termSize
  global mode
  
  # Main Loop
  
  while run:
    
    # Server disconnect
    
    if clientServer.disconnect:
      
      run = False # Stop running
      
      logging.debug('Server Disconnected') # Logging
      
      break # Stop loop
      
    
    ### Clock ###
    
    tick += 1 # Iterate time ticker
    
    elapsed = time.time() - frameTime # Time since last frame
    time.sleep(max(0, spf - elapsed)) # Pause
    frameTime = time.time() # Update frame time
    
    ### Network ###
    
    while not clientServer.queue.empty(): # While there are messages
      
      message = clientServer.queue.get() # Get message from queue
      
      try:
        processMessage(message) # Process & update
      except Exception as e:
        logging.exception('Server Queue Error') # Logging
      
    
    ### Rendering ###
    
    termSize = stdscr.getmaxyx() # Terminal size (Lines/Height, Columns/Width)
    
    termTooSmall = False # Too small base case
      
    if termSize[0] < screenHeight: # Height too small
      
      termTooSmall = True # Set too small
      
      stdscr.clear() # Clear
      
      text = ( # Output text
        'Terminal height too small!\n' +
        str(termSize[0]) + ' of ' +
        str(screenHeight) + ' lines'
      )
      
      stdscr.addstr(0, 0, text, curses.color_pair(12)) # Out
      
      stdscr.refresh() # Refresh
      
    elif termSize[1] < screenWidth : # Width too small
      
      termTooSmall = True # Set too small
      
      stdscr.clear() # Clear
      
      text = ( # Output text
        'Terminal width too small!\n' +
        str(termSize[1]) + ' of ' +
        str(screenWidth) + ' columns'
      )
      
      stdscr.addstr(0, 0, text, curses.color_pair(12)) # Out
      
      stdscr.refresh() # Refresh
      
    else: # Everything is fine
      
      try: # Try because resizing terminal acts funny
        
        render(stdscr)
        
      except Exception as e:
        
        # Screen
        stdscr.clear()
        stdscr.addstr(0, 0, 'Rendering Error', curses.color_pair(10))
        stdscr.refresh()
        
        logging.exception('Rendering Error') # Logging
        
      
    
    ### Key Input ###
    
    key = stdscr.getch()
    
    # Menus
    
    if mainMenu.active:
      
      selectedOption = mainMenu.key(key)
      
      if selectedOption > -1:
        logging.debug('Main Menu Option: ' + str(selectedOption)) # Logging
      
      if selectedOption == 0: # Quit
        run = False
      
      elif selectedOption == 3: # Paint
        paintMenu.active = True
      
      elif selectedOption == 4: # Stamps
        stampMenu.active = True
      
    
    elif tableMenu.active:
      
      selectedOption = tableMenu.key(key)
      
      if selectedOption > -1:
        logging.debug('Table Menu Option: ' + str(selectedOption)) # Logging
      
    
    elif paintMenu.active:
      
      selectedOption = paintMenu.key(key)
      
      if selectedOption == 8:
        paintMenuBright.active = True # Open Bright Paint Menu
      
      elif selectedOption == 9:
        stampMenu.active = True # Open Stamp Menu
      
      elif selectedOption > -1:
        
        clientServer.send( # Send
          'color:' + json.dumps([[
            selectedOption + 1, # Color
            selected[0], # y
            selected[1], # x
          ]])
        )
        
        logging.debug('Paint Menu Option: ' + str(selectedOption)) # Logging
        
      
    
    elif paintMenuBright.active:
      
      selectedOption = paintMenuBright.key(key)
      
      if selectedOption > -1:
        
        clientServer.send( # Send
          'color:' + json.dumps([[
            selectedOption + 1 + 8, # Color
            selected[0], # y
            selected[1], # x
          ]])
        )
        
        logging.debug('Paint Menu Bright Option: ' + str(selectedOption)) # Logging
        
      
    
    elif stampMenu.active:
      
      selectedOption = stampMenu.key(key)
      
      if selectedOption > -1:
        
        try:
            
          data = stampData[selectedOption] # Un-relative data
          newData = [] # Data to send
          
          for arr in data: # Adjust to selected position
            newData.append([
              arr[0], # Color
              arr[1] + selected[0], # y
              arr[2] + selected[1] # x 
            ])
            
          
          clientServer.send( # Send
            'color:' + json.dumps(newData)
          )
        
        except:
          logging.exception('Failed to Generate Stamp')
          
        logging.debug('Stamp Menu Option: ' + str(selectedOption)) # Logging
        
      
    
    # Quit
    
    elif compareKey(key, 'quit'):
      
      if termTooSmall: # If too small
        run = False
      
      elif mode == 0: # Otherwise
        mainMenu.active = True # Activate main menu
      
    
    # Movements
    
    elif compareKey(key, 'down') : selected = (selected[0] + 1, selected[1])
    elif compareKey(key, 'up')   : selected = (selected[0] - 1, selected[1])
    elif compareKey(key, 'right'): selected = (selected[0], selected[1] + 1)
    elif compareKey(key, 'left') : selected = (selected[0], selected[1] - 1)
    
    elif compareKey(key, 'downFast') : selected = (selected[0] + 5, selected[1])
    elif compareKey(key, 'upFast')   : selected = (selected[0] - 5, selected[1])
    elif compareKey(key, 'rightFast'): selected = (selected[0], selected[1] + 5)
    elif compareKey(key, 'leftFast') : selected = (selected[0], selected[1] - 5)
    
    # Other keys
    
    elif compareKey(key, 'select') and not termTooSmall and mode == 0: # Select space
      
      tableMenu.active = True
      
    
    elif compareKey(key, 'cancel') and not termTooSmall: # Cancel / Exit below/misc
      
      if mode == 2: # If help mode
        mode = 0 # Exit
      
    
    elif compareKey(key, 'help') and not termTooSmall: # Help
      
      mode = 2 # Set mode to help
      
    
    elif compareKey(key, 'chat') and not termTooSmall: # Chat
      
      curses.echo() # Allow echo
      stdscr.nodelay(False) # Block until input
      
      stdscr.addstr( # Cursor
        chatWindow.y + chatWindow.height - 2,
        chatWindow.x + 1,
        '> '
      )
      
      message = stdscr.getstr( # Get message
        chatWindow.y + chatWindow.height - 2,
        chatWindow.x + 3,
        chatWindow.width - 4
      ).decode()
      
      if message != '': clientServer.send('msg:' + message) # Send
      
      curses.noecho() # Reset to no echo
      stdscr.nodelay(True) # Reset to non-blocking
      
    
    elif compareKey(key, 'buzzer') and not termTooSmall: # Buzzer
      
      curses.beep() # Beep
      
      timeNow = datetime.datetime.now() # Current time down to ms
      
      mStr = str(timeNow.minute) # Minute string
      while len(mStr) < 2: # While too short
        mStr = '0' + mStr # Add '0'
      
      sStr = str(timeNow.second) # Minute string
      while len(sStr) < 2: # While too short
        sStr = '0' + sStr # Add '0'
      
      msStr = str(timeNow.microsecond) # Micro second string
      while len(msStr) < 6: # While too short
        msStr = '0' + msStr # Add '0'
      
      timeStr = ( # String to send
        mStr + ':' + sStr + '.' + msStr
      )
      
      clientServer.send('buzz:*Buzzer* at ' + timeStr) # Send
      
      logging.debug('Buzzer at ' + str(timeNow)) # Logging
      
    
    elif compareKey(key, 'changeUN') and not termTooSmall and mode == 0: # Username
      
      curses.echo() # Allow echo
      stdscr.nodelay(False) # Block until input
      
      contextWindow.renderBackground(stdscr) # Clear context
      
      stdscr.addstr( # Header
        contextWindow.y + 1,
        contextWindow.x + 1,
        'Change Username'
      )
      
      stdscr.addstr( # Original UN
        contextWindow.y + 2,
        contextWindow.x + 1,
        ('Originally: "' + clientServer.name + '"')[:contextWindow.width - 2]
      )
      
      stdscr.addstr( # Cursor
        contextWindow.y + 3,
        contextWindow.x + 1,
        '> '
      )
      
      clientServer.name = stdscr.getstr( # Get message
        contextWindow.y + 3,
        contextWindow.x + 3
      ).decode()
      
      clientServer.send('un:' + clientServer.name) # Send
      
      curses.noecho() # Reset to no echo
      stdscr.nodelay(True) # Reset to non-blocking
      
    
    elif compareKey(key, 'paint') and not termTooSmall and mode == 0: # Paint
      
      paintMenu.active = True
      
    
    # Clamp Movements
    
    if key != -1: # If there was a keypress
      
      try: # Log key
        logging.debug('Key: ' + chr(key) + ' (' + str(key) + ')') # Normal
      except:
        logging.debug('Key: Error (' + str(key) + ')') # Error
      
      # Clamp
      
      selected = (
        max(min(selected[0], tableWindow.height - 3), 0),
        max(min(selected[1], tableWindow.width - 3), 0)
      )
      
      logging.debug('Selected: ' + str(selected))
      
    
  

# Try: Wrapper

try:
  curses.wrapper(main)
except Exception as e:
  
  logging.exception('Fatal Error') # Log
  
  # Error message
  print('\033[97;41mFatal Error\033[0m\n' + str(e))
  

### Post-Loop ###

if clientServer.disconnect: # Killed due to disconnect?
  print('\033[97;41mDisconnected From Server\033[0m') # Print

if pinFailed: # Killed due to PIN failure?
  print('\033[30;103mPIN Failed\033[0m') # Print

clientServer.close() # Close server

print('Good Bye!')
