import streamlit as st
from streamlit_autorefresh import st_autorefresh

# 1. Trigger automatic refresh every 2 seconds to keep both screens in sync
st_autorefresh(interval=2000, key="gamerefresh")

st.title("🧩 Mastermind Mania")
st.caption("A 2-Player Split-Screen Code Cracking Game")

# 2. Setup Global Server Memory (Supports multiple independent rooms)
@st.cache_resource(validate=None)
def get_global_server():
    return {}  # Holds multiple rooms: { "ROOM_XYZ": { game_data } }

server = get_global_server()

# Room Selection Sidebar
st.sidebar.header("🚪 Matchmaking")
room_id = st.sidebar.text_input("Room Code:", value="LOBBY").strip().upper()

# Initialize room if it doesn't exist yet
if room_id not in server:
    server[room_id] = {
        "p1_active": False,
        "p2_active": False,
        "p1_secret": None,   # Set by P1, guessed by P2
        "p2_secret": None,   # Set by P2, guessed by P1
        "p1_guesses": [],    # P1's attempts to crack P2's code
        "p2_guesses": [],    # P2's attempts to crack P1's code
        "turn": "Player 1",  # Alternating turns
        "winner": None
    }

game = server[room_id]

# 3. Setup Local Browser Memory (Unique to each player's tab, scoped by room)
role_key = f"role_{room_id}"
if role_key not in st.session_state:
    st.session_state[role_key] = None

# --- PHASE 1: CHOOSE PLAYER ROLE ---
if not st.session_state[role_key]:
    st.subheader(f"Join Room: **{room_id}**")
    st.write("Select your role to join the match:")
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button("Join as Player 1", disabled=game["p1_active"]):
            game["p1_active"] = True
            st.session_state[role_key] = "Player 1"
            st.rerun()
            
    with col2:
        if st.button("Join as Player 2", disabled=game["p2_active"]):
            game["p2_active"] = True
            st.session_state[role_key] = "Player 2"
            st.rerun()
            
    if st.button("🔄 Reset Current Room (If game gets stuck)"):
        server.pop(room_id, None)
        st.rerun()
    st.stop()

# Display current user role
my_role = st.session_state[role_key]
st.sidebar.success(f"Logged in as: **{my_role}**")
st.sidebar.info(f"📍 Room: **{room_id}**")

# --- PHASE 2: SECRET CODE SETUP ---
opponent_role = "Player 2" if my_role == "Player 1" else "Player 1"

my_secret_key = "p1_secret" if my_role == "Player 1" else "p2_secret"
opp_secret_key = "p2_secret" if my_role == "Player 1" else "p1_secret"

if not game[my_secret_key]:
    st.subheader("🔒 Set Your Secret Code")
    secret_input = st.text_input(
        "Enter a 5-digit secret code for your opponent to guess:", 
        type="password", 
        max_chars=5,
        key="secret_input_field"
    )
    if st.button("Lock Code"):
        if len(secret_input) == 5 and secret_input.isdigit():
            game[my_secret_key] = secret_input
            st.rerun()
        else:
            st.error("Please enter exactly 5 numbers!")
    st.stop()

# Wait for opponent to lock code
if not game[opp_secret_key]:
    st.info(f"⌛ Waiting for {opponent_role} to lock in their secret code...")
    st.stop()


# --- HELPER FUNCTION: MASTERMIND LOGIC ---
def calculate_feedback(guess, secret):
    """Calculates exact matches (bulls) and partial matches (cows)."""
    exact = sum(1 for g, s in zip(guess, secret) if g == s)
    
    guess_rem = [g for g, s in zip(guess, secret) if g != s]
    secret_rem = [s for g, s in zip(guess, secret) if g != s]
    
    partial = 0
    for digit in guess_rem:
        if digit in secret_rem:
            partial += 1
            secret_rem.remove(digit)
            
    return exact, partial


# --- PHASE 3: THE GAMEPLAY LOOP ---
st.subheader("🎯 Crack the Code!")

# Calculate total tries used by each player
p1_tries = len(game["p1_guesses"])
p2_tries = len(game["p2_guesses"])

# Check Game-Over Conditions
if game["winner"]:
    if game["winner"] == my_role:
        st.balloons()
        st.success("🎉 You cracked the code first! You win Mastermind Mania!")
    else:
        st.error(f"💀 {game['winner']} cracked your code first! You lose.")
    
    if st.button("Play Again (Reset Room)"):
        server.pop(room_id, None)
        st.session_state[role_key] = None
        st.rerun()
    st.stop()

# Out of tries check
elif p1_tries >= 12 and p2_tries >= 12:
    st.warning("💥 GAME OVER! Both players ran out of their 12 tries!")
    st.info(f"Player 1's secret code was: `{game['p1_secret']}`")
    st.info(f"Player 2's secret code was: `{game['p2_secret']}`")
    
    if st.button("Try Again (Reset Room)"):
        server.pop(room_id, None)
        st.session_state[role_key] = None
        st.rerun()
    st.stop()

my_tries = p1_tries if my_role == "Player 1" else p2_tries
tries_left = 12 - my_tries

# Display current try status
if tries_left > 0:
    st.sidebar.metric(label="Tries Remaining", value=f"{tries_left} / 12")
else:
    st.sidebar.error("❌ Out of tries!")

# Active Turn Logic
my_turn = game["turn"] == my_role
target_secret = game[opp_secret_key]

if my_turn and tries_left > 0:
    st.warning("👉 It is YOUR turn to guess!")
elif my_turn and tries_left <= 0:
    st.info(f"⌛ Out of tries. Waiting for {opponent_role} to finish their remaining attempts...")
else:
    st.info(f"⏳ Waiting for {opponent_role} to make their move...")

# Guess Input Form
with st.form("guess_form", clear_on_submit=True):
    guess_input = st.text_input("Enter your 5-digit guess:", max_chars=5, placeholder="e.g., 12345")
    submit_guess = st.form_submit_button("Submit Guess", disabled=not my_turn or tries_left <= 0)

if submit_guess and my_turn:
    if len(guess_input) == 5 and guess_input.isdigit():
        exact, partial = calculate_feedback(guess_input, target_secret)
        
        # Save guess record to global memory
        record = {"guess": guess_input, "exact": exact, "partial": partial}
        if my_role == "Player 1":
            game["p1_guesses"].append(record)
            p1_tries += 1  
        else:
            game["p2_guesses"].append(record)
            p2_tries += 1  
            
        # Check Win Condition
        if exact == 5:
            game["winner"] = my_role
        else:
            # Alternating turn logic that accounts for someone being out of tries
            opp_tries = p2_tries if my_role == "Player 1" else p1_tries
            opp_tries_left = 12 - opp_tries
            
            if opp_tries_left > 0:
                game["turn"] = opponent_role
            else:
                game["turn"] = my_role  
            
        st.rerun()
    else:
        st.error("Guess must be exactly 5 digits.")

# --- PHASE 4: DISPLAY HISTORY SIDE-BY-SIDE ---
col_left, col_right = st.columns(2)

with col_left:
    st.write("**Your Guesses:**")
    my_display_list = game["p1_guesses" if my_role == "Player 1" else "p2_guesses"]
    for idx, g in enumerate(reversed(my_display_list)):
        st.write(f"• `{g['guess']}` ➡️ **Exact:** {g['exact']} | **Partial:** {g['partial']}")

with col_right:
    st.write(f"**{opponent_role}'s Progress:**")
    opp_list = game["p2_guesses" if my_role == "Player 1" else "p1_guesses"]
    st.write(f"Opponent has made **{len(opp_list)}** attempts.")
    if opp_list:
        last_g = opp_list[-1]
        st.caption(f"Last feedback: Exact: {last_g['exact']}, Partial: {last_g['partial']}")

# Leave Room Action
if st.sidebar.button("🚪 Leave Current Room"):
    if my_role == "Player 1":
        game["p1_active"] = False
    else:
        game["p2_active"] = False
    st.session_state[role_key] = None
    st.rerun()