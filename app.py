import streamlit as st
import pandas as pd
import random

st.set_page_config(page_title="Ultimate Draft", layout="wide")
st.title("⚽ Ultimate Draft Engine")

# --- INITIALIZE STATE ---
if "game_stage" not in st.session_state: st.session_state.game_stage = "setup"
if "current_round" not in st.session_state: st.session_state.current_round = 1
if "teams" not in st.session_state: st.session_state.teams = {}
if "budgets" not in st.session_state: st.session_state.budgets = {}
if "all_drafted" not in st.session_state: st.session_state.all_drafted = []

@st.cache_data(show_spinner=False)
def load_data():
    url = "https://docs.google.com/spreadsheets/d/1DaHHQ3OHZSvuWzH0dVo_fUwmt_DLUlTzRsBP4A5qpMc/export?format=csv"
    try:
        df = pd.read_csv(url)
        df.columns = [str(c).strip().lower() for c in df.columns]
        return df
    except:
        return pd.DataFrame([{"name": "Messi", "position": "RW", "image_url": "https://img.a.transfermarkt.technology/portrait/header/28003-1710080339.jpg"}])

df_players = load_data()
special_cards = ["Steal", "Switch", "Just Say No", "Protect"]

# --- SETUP STAGE ---
if st.session_state.game_stage == "setup":
    st.subheader("Game Setup")
    num_managers = st.number_input("Number of Managers:", 1, 8, 3)
    num_shown = st.number_input("Visible Players per round:", 1, 10, 3)
    num_mystery = st.number_input("Mystery Slots per round:", 0, 10, 2)
    
    manager_names = []
    manager_budgets = []
    for i in range(num_managers):
        col1, col2 = st.columns(2)
        manager_names.append(col1.text_input(f"Manager {i+1} Name", f"Manager {i+1}", key=f"n_{i}"))
        manager_budgets.append(col2.number_input(f"Budget M{i+1}", value=600, key=f"b_{i}"))

    if st.button("🚀 Start Draft"):
        st.session_state.drafters = manager_names
        st.session_state.budgets = {manager_names[i]: manager_budgets[i] for i in range(num_managers)}
        st.session_state.num_shown = num_shown
        st.session_state.num_mystery = num_mystery
        st.session_state.teams = {name: [] for name in manager_names}
        st.session_state.all_drafted = []
        st.session_state.game_stage = "drafting"
        st.session_state.current_round = 1
        st.session_state.round_generated = False
        st.rerun()

# --- DRAFTING STAGE ---
elif st.session_state.game_stage == "drafting":
    positions = ["GK", "CB", "LB", "RB", "CM", "LW", "RW", "ST"]
    if st.session_state.current_round > len(positions):
        st.title("🏆 DRAFT COMPLETE!")
        st.write("### Final Teams")
        st.json(st.session_state.teams)
        if st.button("🔄 New Game"):
            st.session_state.game_stage = "setup"
            st.rerun()
        st.stop()

    # --- SIDEBAR: TEAM/BUDGET TRACKER ---
    with st.sidebar:
        st.subheader("Manager Status")
        for m in st.session_state.drafters:
            st.write(f"**{m}** (Budget: {st.session_state.budgets[m]})")
            st.write(st.session_state.teams[m])
            st.divider()

    curr_pos = positions[st.session_state.current_round-1]
    st.title(f"Round {st.session_state.current_round}: {curr_pos}")

    if not st.session_state.round_generated:
        # Get players for this position, minus those already drafted
        all_avail = df_players[(df_players['position'].str.upper() == curr_pos) & (~df_players['name'].isin(st.session_state.all_drafted))]
        
        # 1. Visible Pool
        pool = [{"type": "player", "data": p, "revealed": True} for p in all_avail.sample(min(st.session_state.num_shown, len(all_avail))).to_dict(orient="records")]
        
        # 2. Mystery Pool (Requirement: Slot 0 MUST be a player)
        for i in range(st.session_state.num_mystery):
            if i == 0:
                pool.append({"type": "player", "data": all_avail.sample(1).iloc[0].to_dict(), "revealed": False})
            else:
                if random.choice(["player", "special"]) == "special":
                    pool.append({"type": "special", "data": random.choice(special_cards), "revealed": False})
                else:
                    pool.append({"type": "player", "data": all_avail.sample(1).iloc[0].to_dict(), "revealed": False})
        
        random.shuffle(pool)
        st.session_state.round_pool = pool
        st.session_state.round_generated = True

    # Display Cards
    cols = st.columns(len(st.session_state.round_pool))
    for i, item in enumerate(st.session_state.round_pool):
        with cols[i]:
            if not item["revealed"]:
                st.image("https://media.giphy.com/media/l0HlRnAWX5eUXU0qQ/giphy.gif")
                if st.button("Reveal", key=f"rev_{i}"):
                    item["revealed"] = True
                    st.rerun()
            else:
                if item["type"] == "player":
                    img = item["data"].get("image_url", "")
                    st.image(img if "http" in str(img) else "https://upload.wikimedia.org/wikipedia/commons/thumb/a/ac/No_image_available.svg/300px-No_image_available.svg.png")
                    st.write(f"**{item['data'].get('name', 'Player')}**")
                    mgr = st.selectbox("Manager:", st.session_state.drafters, key=f"mgr_{i}")
                    bid = st.number_input("Bid Amount:", min_value=0, max_value=st.session_state.budgets.get(mgr, 0), key=f"bid_{i}")
                    if st.button("Draft", key=f"lock_{i}"):
                        st.session_state.budgets[mgr] -= bid
                        st.session_state.teams[mgr].append(item["data"].get("name"))
                        st.session_state.all_drafted.append(item["data"].get("name"))
                        st.success("Drafted!")
                        st.rerun()
                else:
                    st.subheader("🃏 SPECIAL CARD")
                    st.write(f"### {item['data']}")
                    mgr = st.selectbox("Manager:", st.session_state.drafters, key=f"mgr_{i}")
                    if st.button("Claim (FREE)", key=f"lock_{i}"):
                        st.session_state.teams[mgr].append(item["data"])
                        st.success("Claimed!")
                        st.rerun()

    if st.button("➡️ Proceed to Next Round"):
        st.session_state.current_round += 1
        st.session_state.round_generated = False
        st.rerun()
