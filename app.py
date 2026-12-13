import json
import pandas as pd
import streamlit as st

st.set_page_config(page_title="What should the home row show?", layout="wide")
st.title("What should the home row show?")
st.caption("Business First ML  |  Collaborative filtering case  |  Item-based recommendations from MovieLens ratings")

m = json.load(open("model.json"))
titles = m["titles"]
by_title = {v: k for k, v in titles.items()}

# ---- A new subscriber picks favourites: the answer to the cold start problem
st.sidebar.header("You, as a new subscriber")
options = sorted(titles.values())
picks = st.sidebar.multiselect("Pick up to five films you like", options, default=["Toy Story (1995)", "Finding Nemo (2003)"], max_selections=5)

# ---- Item-based scoring: add up the similarities of each pick's neighbours
scores, reason = {}, {}
for t in picks:
    for other, sim in m["neighbours"][by_title[t]]:
        other = str(other)
        if titles.get(other) in picks:
            continue
        scores[other] = scores.get(other, 0) + sim
        if sim > reason.get(other, ("", 0))[1]:
            reason[other] = (t, sim)
row = sorted(scores, key=scores.get, reverse=True)[:10]

c1, c2 = st.columns(2)
with c1:
    st.subheader("Your personalised row")
    if not picks:
        st.info("Pick at least one film. With no history, the platform can only show the popular row: the cold start problem.")
    for i, f in enumerate(row, 1):
        st.write(f"{i}. **{titles[f]}**  \nbecause you liked {reason[f][0]}")
with c2:
    st.subheader("The popular row (today)")
    shown = [str(f) for f in m["popular"] if titles.get(str(f)) not in picks][:10]
    for i, f in enumerate(shown, 1):
        st.write(f"{i}. {titles[f]}")
    overlap = len(set(row) & set(shown))
    st.metric("Films in both rows", f"{overlap} of 10")

# ---- Model results from the honest test in the notebook
st.subheader("Model results on the test: each subscriber's latest 20% of ratings")
board = pd.DataFrame(m["scoreboard"]).T
st.dataframe(board.round(3))

# ---- Business outcome under the user's assumptions
st.sidebar.header("Business assumptions")
subs = st.sidebar.number_input("Subscribers (lakh)", 0.5, 500.0, 10.0, step=0.5)
visits = st.sidebar.slider("Home-screen visits per subscriber per month", 1, 60, 20)
play = st.sidebar.slider("Chance a relevant film shown is played (%)", 1, 30, 10) / 100
value = st.sidebar.number_input("Value of one extra play (₹)", 0.0, 20.0, 2.0, step=0.5)
costs = {}
for name, default in zip(board.index, [5, 40, 25, 50]):
    costs[name] = st.sidebar.number_input(f"Run cost, {name} (₹ lakh a year)", 0, 1000, default, step=5)

econ = pd.DataFrame(index=board.index)
econ["Relevant films per row"] = board["Precision@10"] * 10
econ["Value (₹ lakh)"] = subs * 1e5 * visits * 12 * econ["Relevant films per row"] * play * value / 1e5
econ["Run cost (₹ lakh)"] = pd.Series(costs)
econ["Net value (₹ lakh)"] = econ["Value (₹ lakh)"] - econ["Run cost (₹ lakh)"]
econ["Net gain over popularity (₹ lakh)"] = econ["Net value (₹ lakh)"] - econ["Net value (₹ lakh)"].iloc[0]
best = econ["Net value (₹ lakh)"].idxmax()

st.subheader("Business outcome")
b1, b2 = st.columns(2)
b1.metric("Best method under your assumptions", best)
b2.metric("Its net gain over the popular row", f"₹{econ.loc[best, 'Net gain over popularity (₹ lakh)']:,.1f} lakh a year")
st.dataframe(econ.round(1))
st.bar_chart(econ["Net gain over popularity (₹ lakh)"])
st.write("Value = subscribers x visits x 12 months x relevant films per row x play rate x value per play. These are planning assumptions, not measured results.")
