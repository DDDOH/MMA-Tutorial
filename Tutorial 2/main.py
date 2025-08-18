"""
Tutorial 2: Ranking with NumPy + Optional LLM Integration

What this script shows:
- Create sample property & user DataFrames
- Vectorized scoring: environment match, group-size fit, price fit
- Rank top 3 properties per user
- (Optional) Enrich the original properties catalog with short LLM-generated blurbs via OpenRouter

Requirements:
    pip install pandas numpy openai tabulate progressbar2

For Part C (optional):
    Export your OpenRouter API key before running:
        export OPENROUTER_API_KEY="sk-..."
"""

from __future__ import annotations
import os
import json
import numpy as np
import pandas as pd
from openai import OpenAI
from tabulate import tabulate
import progressbar


# ------------------------------
# Sample Data
# ------------------------------
def make_sample_properties() -> pd.DataFrame:
    data = [
        {
            "property_id": 1,
            "location": "Banff",
            "environment": "mountain",
            "price_per_night": 180,
            "max_occupancy": 4,
            "features": ["hot tub", "fireplace", "ski-in/ski-out"],
            "tags": ["cozy", "remote", "family-friendly"],
        },
        {
            "property_id": 2,
            "location": "Miami Beach",
            "environment": "beach",
            "price_per_night": 240,
            "max_occupancy": 2,
            "features": ["ocean view", "balcony", "pool"],
            "tags": ["beachfront", "sunny", "walkable"],
        },
        {
            "property_id": 3,
            "location": "Toronto",
            "environment": "city",
            "price_per_night": 150,
            "max_occupancy": 3,
            "features": ["downtown", "wifi", "gym"],
            "tags": ["central", "nightlife"],
        },
        {
            "property_id": 4,
            "location": "Whistler",
            "environment": "mountain",
            "price_per_night": 320,
            "max_occupancy": 6,
            "features": ["sauna", "fireplace", "garage"],
            "tags": ["ski", "family-friendly", "spacious"],
        },
        {
            "property_id": 5,
            "location": "Maui",
            "environment": "beach",
            "price_per_night": 210,
            "max_occupancy": 4,
            "features": ["lanai", "pool", "grill"],
            "tags": ["beachfront", "relaxing"],
        },
    ]
    return pd.DataFrame(data)


def make_sample_users() -> pd.DataFrame:
    data = [
        {
            "user_id": "U001",
            "name": "Ava",
            "group_size": 2,
            "preferred_environment": "beach",
            "budget": 220,
        },
        {
            "user_id": "U002",
            "name": "Ben",
            "group_size": 4,
            "preferred_environment": "mountain",
            "budget": 250,
        },
        {
            "user_id": "U003",
            "name": "Chen",
            "group_size": 3,
            "preferred_environment": "city",
            "budget": 170,
        },
    ]
    return pd.DataFrame(data)


# ------------------------------
# Part A: Vectorized Scoring
# ------------------------------
def price_score_vectorized(price: np.ndarray, budget: float, alpha: float = 2.0) -> np.ndarray:
    """
    Price-fit score in [0,1].
    - If under budget: 0.7..1.0 (cheaper is good but not dominating)
    - If over budget: exponential decay with gap
    """
    price_ratio = price / max(budget, 1e-9)
    under = price_ratio <= 1.0
    score = np.empty_like(price_ratio, dtype=float)
    # 0.7 at free, 1.0 at exactly budget
    score[under] = 0.7 + 0.3 * price_ratio[under]
    score[~under] = np.exp(-alpha * (price_ratio[~under] - 1.0))
    return np.clip(score, 0.0, 1.0)


def group_fit_score_vectorized(max_occ: np.ndarray, group_size: int) -> np.ndarray:
    """
    Group-fit score in [0,1].
    - Perfect (1.0) if max_occupancy >= group_size
    - Otherwise: 1 - deficit/group_size (floored at 0)
    """
    deficit = np.maximum(0, group_size - max_occ)
    raw = 1.0 - (deficit / max(group_size, 1))
    return np.clip(raw, 0.0, 1.0)


def environment_score_vectorized(envs: np.ndarray, preferred: str) -> np.ndarray:
    """
    Exact match = 1.0, otherwise 0.0.
    """
    return (envs == preferred).astype(float)


def score_properties_for_user(
    user_row: pd.Series,
    properties_df: pd.DataFrame,
    weights: dict[str, float] | None = None,
) -> pd.Series:
    """
    Compute a weighted score for each property for a single user.
    Returns a pandas Series aligned to properties_df.index.
    """
    if weights is None:
        weights = {"env": 0.4, "group": 0.3, "price": 0.3}

    envs = properties_df["environment"].to_numpy()
    max_occ = properties_df["max_occupancy"].to_numpy()
    prices = properties_df["price_per_night"].to_numpy()

    s_env = environment_score_vectorized(
        envs, user_row["preferred_environment"])
    s_group = group_fit_score_vectorized(max_occ, int(user_row["group_size"]))
    s_price = price_score_vectorized(prices, float(user_row["budget"]))

    total = weights["env"] * s_env + weights["group"] * \
        s_group + weights["price"] * s_price
    return pd.Series(total, index=properties_df.index, name="score")


# ------------------------------
# Part B: Top-k Ranking per User
# ------------------------------
def top_k_per_user(users_df: pd.DataFrame, props_df: pd.DataFrame, k: int = 3) -> pd.DataFrame:
    """
    For each user, compute scores against all properties and return top-k rows.
    """
    rows = []
    for _, u in users_df.iterrows():
        scores = score_properties_for_user(u, props_df)
        ranked_idx = scores.sort_values(ascending=False).head(k).index
        top_props = props_df.loc[ranked_idx].copy()
        top_props["score"] = scores.loc[ranked_idx].values
        top_props["user_id"] = u["user_id"]
        top_props["name"] = u["name"]
        rows.append(top_props)

    out = pd.concat(rows, axis=0).reset_index(drop=True)
    cols = [
        "user_id", "name", "property_id", "location", "environment",
        "max_occupancy", "price_per_night", "score", "features", "tags"
    ]
    return out[cols].sort_values(["user_id", "score"], ascending=[True, False])


def pretty_print_rankings(ranked_df: pd.DataFrame) -> None:
    for user_id, chunk in ranked_df.groupby("user_id", sort=False):
        title = f"Top matches for {chunk['name'].iloc[0]} (User {user_id})"
        view = chunk[["property_id", "location", "environment",
                      "max_occupancy", "price_per_night", "score"]]
        print("\n" + title)
        print(tabulate(view, headers="keys", tablefmt="grid", showindex=False))


# ------------------------------
# Part C: LLM Integration via OpenRouter (property-level blurbs)
# ------------------------------
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
client = OpenAI(base_url="https://openrouter.ai/api/v1",
                api_key=OPENROUTER_API_KEY) if OPENROUTER_API_KEY else None


def generate_llm_summary_for_property(location: str, price_per_night: float, features: list[str]) -> str | None:
    """
    Calls a model via OpenRouter to generate a short, property-specific blurb.
    Skips gracefully if the API key is missing or any error occurs.
    """
    if client is None:
        return None

    prompt = (
        f"Write a playful 2-sentence description for a vacation rental in {location}. "
        f"Typical nightly price is about ${int(price_per_night)}. "
        f"Highlight these features: {', '.join(features)}. "
        f"Keep it concise and positive."
    )

    try:
        completion = client.chat.completions.create(
            extra_headers={
                # Optional. Site URL for rankings on openrouter.ai.
                "HTTP-Referer": "<YOUR_SITE_URL>",
                # Optional. Site title for rankings on openrouter.ai.
                "X-Title": "<YOUR_SITE_NAME>",
            },
            extra_body={},
            model="openai/gpt-oss-20b:free",
            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ]
        )
        return completion.choices[0].message.content
    except Exception as e:
        print(f"[LLM skipped] {e}")
        return f"A cozy rental in {location} (${int(price_per_night)}/night) with features like {', '.join(features)}."


def add_llm_summaries_to_properties(props_df: pd.DataFrame) -> pd.DataFrame:
    """
    Adds a property-centric 'llm_summary' column to the original properties DataFrame.
    Each summary is generic (not personalized to any user).

    Note: You can consider parallelizing the API calls for better performance.
    You can refer to https://github.com/DDDOH/LLM_News/blob/Yufeng/Pure%20LLM%20-%20Embedding/get_embedding.py#L121
    """
    enriched = props_df.copy()
    enriched["llm_summary"] = None

    cache: dict[tuple, str | None] = {}
    # for idx, row in enriched.iterrows() -- code without using progressbar
    for idx, row in progressbar.progressbar(enriched.iterrows(), max_value=len(enriched)):
        key = (row["location"], row["price_per_night"], tuple(row["features"]))
        if key in cache:
            summary = cache[key]
        else:
            summary = generate_llm_summary_for_property(
                location=row["location"],
                price_per_night=float(row["price_per_night"]),
                features=row["features"],
            )
            cache[key] = summary
        enriched.at[idx, "llm_summary"] = summary

    return enriched


# ------------------------------
# Save helper (optional)
# ------------------------------
def save_dataframe_to_json(df: pd.DataFrame, path: str = "df.json") -> None:
    def _to_jsonable(x):
        if isinstance(x, (list, dict)):
            return x
        if isinstance(x, (np.floating, np.integer)):
            return float(x)
        return x

    payload = json.loads(df.to_json(orient="records"))
    payload = [{k: _to_jsonable(v) for k, v in rec.items()} for rec in payload]
    with open(path, "w") as f:
        json.dump(payload, f, indent=2)
    print(f"Saved dataframe to {path}")


# ------------------------------
# Main demo
# ------------------------------
if __name__ == "__main__":
    # Load sample data
    properties = make_sample_properties()
    users = make_sample_users()

    # Part A: Scoring for a given user (example)
    example_user = users.iloc[0]  # Ava
    scores = score_properties_for_user(example_user, properties)
    demo = properties[["property_id", "location",
                       "environment", "price_per_night", "max_occupancy"]].copy()
    demo["score_for_Ava"] = scores
    print("\nVectorized scoring demo for user 'Ava':")
    print(tabulate(demo, headers="keys", tablefmt="grid", showindex=False))

    # Part B: Top 3 per user
    ranked = top_k_per_user(users, properties, k=3)
    pretty_print_rankings(ranked)

    # Part C: Add LLM summaries to the original properties catalog
    properties_with_blurbs = add_llm_summaries_to_properties(properties)
    print("\nProperties catalog with optional LLM summaries (None if skipped):")
    print(tabulate(
        properties_with_blurbs[["property_id",
                                "location", "price_per_night", "llm_summary"]],
        headers="keys", tablefmt="grid", showindex=False
    ))

    # Optionally save rankings to JSON for reuse
    save_dataframe_to_json(properties_with_blurbs, "properties.json")
