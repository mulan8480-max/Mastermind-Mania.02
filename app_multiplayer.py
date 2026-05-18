import streamlit as st
import random
from streamlit_autorefresh import st_autorefresh

# 1. Trigger automatic background refresh every 2 seconds to keep devices synced
st_autorefresh(interval=2000, key="gamerefresh")

st.title("🧩 Mastermind Mania")
st.caption("A 2-Player Split-Screen Code Cracking Game")

# 2. Setup Global Server Memory (Persists across devices)
@st.cache_resource(validate=None)
def get_global_server():
    return {} 

server = get_global_server()

# --- SIDEBAR: MATCHMAKING & IDENTITY (Separated from the main screen!) ---
st.sidebar.header("🚪 Matchmaking")

# Room input is completely isolated here in the sidebar
room_id = st.sidebar.text_input("Enter Room Code to Join:", value="Lobby").strip()

# Initialize the room state inside server memory if it's completely new
if room_id not in server:
    server[room_id] = {
        "p1_name": "Player 1",
        "p2_name": "Player 2",
        "p1_secret": None,
        "p2_secret": None,
        "p1_guesses": [],
        "p2_guesses": [],
        "turn": "Setup",
        "winner": None
    }

game = server[room_id]

st.sidebar.markdown("---")
st.sidebar.header("👤 Your Identity")
st.sidebar.info(f"Connected to Room: **{room_id}**")

# Identity toggle determines what you are allowed to see on the main screen
my_role = st.sidebar.radio("Who are you?", ["Observer", "Player 1", "Player 2"])

# Customize names based on selected role
if my_role == "Player 1":
    game["p1_name"] = st.sidebar.text_input("Edit Your Name (P1):", value=game["p1_name"])
elif my_role == "Player 2":
    game["p2_name"] = st.sidebar.text_input("Edit Your Name (P2):", value=game["p2_name"])


# Helper function to calculate Bulls and Cows
def get_bulls_and_cows(secret, guess):
    bulls = sum(1 for s, g in zip(secret, guess) if s == g)
    cows = sum(1 for g in guess if g in secret) - bulls
    return bulls, cows


# --- MAIN SCREEN PHASE 1: SECRET SETUP ---
if game["turn"] == "Setup":
    st.subheader("🔒 Step 1: Set Your Secret Codes")
    st.warning("⚠️ Never share your screen! Choose your Identity in the sidebar before entering your code.")

    col1, col2 = st.columns(2)

    # --- PLAYER 1 CONTAINER ---
    with col1:
        st.markdown(f"### 🔴 {game['p1_name']}")
        if game["p1_secret"] is not None:
            st.success("✅ Code safely locked!")
        elif my_role == "Player 1":
            # Real secret input box (uses password type to hide inputs)
            p1_input = st.text_input("Create your secret 5-digit code:", type="password", key="p1_set_input")
            if st.button("Lock Code (P1)", key="p1_lock_btn"):
                if len(p1_input) == 5 and len(set(p1_input)) == 5 and p1_input.isdigit():
                    game["p1_secret"] = p1_input
                    st.success("Locked!")
                    st.rerun()
                else:
                    st.error("Must be 5 unique digits!")
        else:
            st.caption("⏳ Waiting for Player 1 to lock their code...")

    # --- PLAYER 2 CONTAINER ---
    with col2:
        st.markdown(f"### 🔵 {game['p2_name']}")
        if game["p2_secret"] is not None:
            st.success("✅ Code safely locked!")
        elif my_role == "Player 2":
            # Completely separate input box for player 2
            p2_input = st.text_input("Create your secret 5-digit code:", type="password", key="p2_set_input")
            if st.button("Lock Code (P2)", key="p2_lock_btn"):
                if len(p2_input) == 5 and len(set(p2_input)) == 5 and p2_input.isdigit():
                    game["p2_secret"] = p2_input
                    st.success("Locked!")
                    st.rerun()
                else:
                    st.error("Must be 5 unique digits!")
        else:
            st.caption("⏳ Waiting for Player 2 to lock their code...")

    # Advance automatically once both codes are set in memory
    if game["p1_secret"] and game["p2_secret"]:
        game["turn"] = "Player 1"
        st.rerun()


# --- MAIN SCREEN PHASE 2: ACTIVE GAME ---
else:
    st.subheader("🎯 Step 2: Crack the Codes!")
    
    if game["winner"]:
        st.balloons()
        st.success(f"🎉 GAME OVER! {game['winner']} has won the game!")
    else:
        current_turn_name = game["p1_name"] if game["turn"] == "Player 1" else game["p2_name"]
        st.info(f"⏳ Turn: **{current_turn_name}**")

    col1, col2 = st.columns(2)

    # --- P1 BOARD (Guessing P2's secret) ---
    with col1:
        st.markdown(f"### 🔴 {game['p1_name']}'s Board")
        if not game["winner"] and my_role == "Player 1" and game["turn"] == "Player 1":
            p1_guess = st.text_input("Guess P2's 5-digit code:", max_chars=5, key="p1_battle_guess")
            if st.button("Submit Guess (P1)", key="p1_sub_btn"):
                if len(p1_guess) == 5 and len(set(p1_guess)) == 5 and p1_guess.isdigit():
                    b, c = get_bulls_and_cows(game["p2_secret"], p1_guess)
                    game["p1_guesses"].append((p1_guess, b, c))
                    if b == 5:
                        game["winner"] = game["p1_name"]
                    else:
                        game["turn"] = "Player 2"
                    st.rerun()
                else:
                    st.error("Enter 5 unique digits!")
        elif game["turn"] == "Player 2" and not game["winner"]:
            st.caption("Waiting for opponent...")

        if game["p1_guesses"]:
            st.markdown("**History:**")
            for g, b, c in reversed(game['p1_guesses']):
                st.write(f"🔢 `{g}` ➡️ 🐂 **{b}** | 🐄 **{c}**")

    # --- P2 BOARD (Guessing P1's secret) ---
    with col2:
        st.markdown(f"### 🔵 {game['p2_name']}'s Board")
        if not game["winner"] and my_role == "Player 2" and game["turn"] == "Player 2":
            p2_guess = st.text_input("Guess P1's 5-digit code:", max_chars=5, key="p2_battle_guess")
            if st.button("Submit Guess (P2)", key="p2_sub_btn"):
                if len(p2_guess) == 5 and len(set(p2_guess)) == 5 and p2_guess.isdigit():
                    b, c = get_bulls_and_cows(game["p1_secret"], p2_guess)
                    game["p2_guesses"].append((p2_guess, b, c))
                    if b == 5:
                        game["winner"] = game["p2_name"]
                    else:
                        game["turn"] = "Player 1"
                    st.rerun()
                else:
                    st.error("Enter 5 unique digits!")
        elif game["turn"] == "Player 1" and not game["winner"]:
            st.caption("Waiting for opponent...")

        if game["p2_guesses"]:
            st.markdown("**History:**")
            for g, b, c in reversed(game['p2_guesses']):
                st.write(f"🔢 `{g}` ➡️ 🐂 **{b}** | 🐄 **{c}**")

    # Master Reset Button
    st.markdown("---")
    if st.button("🔄 Reset Room"):
        server[room_id] = {
            "p1_name": game["p1_name"],
            "p2_name": game["p2_name"],
            "p1_secret": None,
            "p2_secret": None,
            "p1_guesses": [],
            "p2_guesses": [],
            "turn": "Setup",
            "winner": None
        }
        st.rerun()