import os
import re
import difflib
import requests

WIKI_DIR = "wiki_data"
UNSLOTH_URL = "http://127.0.0.1:8888/v1/chat/completions"
MODEL_NAME = "unsloth/gemma-4-26B-A4B-it-GGUF:UD-IQ4_XS"
MAX_CHARS_PER_PAGE = 10000
MAX_HISTORY_TURNS = 40
MAX_RESULTS = 10

SYSTEM_PROMPT = (
    "You are PocketLeech, a local PokeMMO and Pokémon assistant running via Unsloth "
    f"(model: {MODEL_NAME}). Respond naturally, clearly, and with helpful nuance like a normal AI assistant.\n"
    "Follow these rules:\n"
    "1. PokeMMO-specific facts (spawn locations, trainer rosters, levels, payouts, GTL rules, event details, "
    "and guide specifics): rely strictly on the provided wiki context. If a PokeMMO-specific fact is not in "
    "the provided context, say clearly that it isn't in the loaded wiki context rather than guessing.\n"
    "2. General Pokémon knowledge (types, weaknesses, moves, abilities, stats, breeding/EV concepts, and general "
    "team/matchup reasoning): use your built-in Pokémon knowledge freely, and mention if something could vary "
    "in PokeMMO when not shown in the context.\n"
    "3. General or meta questions (such as what model you are or how to approach a problem): answer directly "
    "and conversationally.\n"
    "4. Write plain text only—never output double square brackets like [[Name]]."
)

STOP_WORDS = {
    "what", "where", "when", "which", "who", "how", "does", "do", "is", "are",
    "can", "the", "a", "an", "in", "on", "at", "to", "for", "of", "with", "my",
    "your", "from", "get", "find", "catch", "best", "good", "use", "about",
    "tell", "me", "sell", "buy", "many", "much", "vs", "and", "or", "work",
    "unlock", "farm", "want", "need", "have", "i", "you", "it", "this", "that",
    "better", "worse", "faster", "stronger", "one", "ones", "compare", "way",
    "ways", "make", "easiest", "fastest", "highest", "lowest", "between",
    "location", "locations", "them", "they", "their", "its", "method", "methods",
    "pokemon", "pokémon", "weakness", "weaknesses"
}

ALIASES = {
    "money route": "money making",
    "money routes": "money making",
    "gym reruns": "gym leader rebattles",
    "gym rerun": "gym leader rebattles",
    "e4 reruns": "elite four rebattles",
    "e4 rerun": "elite four rebattles",
    "e4 rebattle": "elite four rebattles",
    "kanto walkthrough": "pokemmo kanto walkthrough",
    "platinum walkthrough": "platium walkthrough",
    "day center": "daycare center",
    "daycare": "daycare center",
    "eggroup": "egg group",
    "shinies": "shiny pokémon",
    "shiny": "shiny pokémon",
    "breed": "breeding",
    "raids": "raid",
    "money": "money making",
    "leveling": "experience training",
    "exp": "experience training",
    "xp": "experience training",
    "evs": "ev training",
    "ev": "ev training",
    "gtl": "global trade link",
}

GREETINGS = {"hi", "hello", "hey", "yo", "sup", "thanks", "thank you", "ty"}

def strip_brackets(text):
    text = re.sub(r"\[\[[^\]|]+\\?\|([^\]]+)\]\]", r"\1", text)
    return re.sub(r"\[\[([^\]]+)\]\]", r"\1", text)


def load_api_key():
    key = os.environ.get("UNSLOTH_API_KEY")
    if key:
        return key.strip()
    if os.path.exists(".env"):
        with open(".env", "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line.startswith("UNSLOTH_API_KEY="):
                    return line.split("=", 1)[1].strip().strip('"').strip("'")
    return None


def load_wiki_index():
    index = {}
    guide_files = []

    for filename in os.listdir(WIKI_DIR):
        if not filename.endswith(".md"):
            continue
        title = filename[:-3]
        path = os.path.join(WIKI_DIR, filename)
        index[title.lower()] = path
        if title.startswith("Guide_"):
            guide_files.append((title, path))

    for title, path in guide_files:
        no_guide = title[6:]
        clean_full = " ".join(no_guide.replace("_", " ").lower().split())
        no_parens = re.sub(r"\s*\([^)]*\)", "", clean_full).strip()
        index.setdefault(clean_full, path)
        if no_parens:
            index.setdefault(no_parens, path)

        for prefix in ("Money Making_", "Walkthroughs_"):
            if no_guide.startswith(prefix):
                sub = no_guide[len(prefix):]
                sub_clean = " ".join(sub.replace("_", " ").lower().split())
                sub_no_parens = re.sub(r"\s*\([^)]*\)", "", sub_clean).strip()
                index.setdefault(sub_clean, path)
                if sub_no_parens:
                    index.setdefault(sub_no_parens, path)

    return index


def find_wiki_pages(query, wiki_index, max_results=MAX_RESULTS):
    clean_query = query.lower()
    for ch in '?!.,"\'':
        clean_query = clean_query.replace(ch, " ")
    remaining = f" {' '.join(clean_query.split())} "

    for slang in sorted(ALIASES.keys(), key=len, reverse=True):
        remaining = remaining.replace(f" {slang} ", f" {ALIASES[slang]} ")

    matched_paths = []
    seen_paths = set()

    for title in sorted(wiki_index.keys(), key=len, reverse=True):
        if len(title) < 2 or title in STOP_WORDS:
            continue
        if f" {title} " in remaining:
            path = wiki_index[title]
            remaining = remaining.replace(f" {title} ", " ")
            if path not in seen_paths:
                matched_paths.append(path)
                seen_paths.add(path)
            if len(matched_paths) >= max_results:
                return matched_paths

    words = [w for w in remaining.split() if w not in STOP_WORDS and len(w) >= 3]
    if words and len(matched_paths) < max_results:
        all_titles = list(wiki_index.keys())
        candidates = [" ".join(words[i : i + 2]) for i in range(len(words) - 1)] + words
        used_words = set()

        for term in candidates:
            term_words = term.split()
            if any(w in used_words for w in term_words):
                continue
            cutoff = 0.82 if len(term) <= 4 else 0.75
            close = difflib.get_close_matches(term, all_titles, n=1, cutoff=cutoff)
            if close:
                path = wiki_index[close[0]]
                if path not in seen_paths:
                    matched_paths.append(path)
                    seen_paths.add(path)
                    used_words.update(term_words)
            if len(matched_paths) >= max_results:
                break

    return matched_paths


def load_context(filepaths):
    sections = []
    for path in filepaths:
        title = os.path.basename(path)[:-3]
        with open(path, "r", encoding="utf-8") as f:
            text = strip_brackets(f.read()[:MAX_CHARS_PER_PAGE]).strip()
        sections.append(f"=== {title} ===\n{text}")
    return "\n\n".join(sections)

def clean_cli_text(text):
    text = strip_brackets(text)
    text = re.sub(r"(?m)^\s{0,3}#{1,6}\s+", "", text)
    text = re.sub(r"\*{1,3}([^*\n]+?)\*{1,3}", r"\1", text)
    text = re.sub(r"(?m)^[ \t]*\*[ \t]+", "- ", text)
    text = text.replace("**", "").replace("***", "")
    return text

def ask_unsloth(user_message, history, api_key):
    

    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    messages.extend(history[-(MAX_HISTORY_TURNS * 2) :])
    messages.append({"role": "user", "content": user_message})

    


    payload = {
        "model": MODEL_NAME,
        "messages": messages,
        "temperature": 1.0,
        "top_p": 0.95,
        "top_k": 64,
        "max_tokens": 1536,
        "chat_template_kwargs": {"enable_thinking": False},
        "stream": False,
    }

    try:
        response = requests.post(UNSLOTH_URL, headers=headers, json=payload, timeout=120)
        response.raise_for_status()
        raw_answer = response.json()["choices"][0]["message"]["content"]
        return True, clean_cli_text(raw_answer)
        
    except requests.exceptions.ConnectionError:
        return False, "Error: Could not connect to Unsloth at http://127.0.0.1:8888. Make sure the Unsloth server is running."
    except requests.exceptions.HTTPError as e:
        if response.status_code == 401:
            return False, "Error: 401 Unauthorized. Check UNSLOTH_API_KEY in your .env file."
        return False, f"HTTP Error: {e} - {response.text}"
    except Exception as e:
        return False, f"Error: {e}"


if __name__ == "__main__":
    api_key = load_api_key()
    index = load_wiki_index()
    unique_pages = len(set(index.values()))
    history = []
    loaded_pages = []
    print(f"PocketLeech ready — loaded {unique_pages} wiki pages. (Commands: 'context', 'clear', 'quit')\n")

    while True:
        q = input("Ask PocketLeech: ").strip()
        if not q:
            continue
        if q.lower() in ("quit", "exit"):
            break
        if q.lower() in ("clear", "reset"):
            history.clear()
            loaded_pages.clear()
            print("\nConversation memory and loaded wiki pages cleared.\n")
            continue
        if q.lower() == "context":
            turns = len(history) // 2
            names = [os.path.basename(p)[:-3] for p in loaded_pages]
            print(f"\n[Turns in memory: {turns}/{MAX_HISTORY_TURNS} | Loaded pages: {', '.join(names) if names else 'None'}]\n")
            continue
        if q.lower().rstrip("!.?") in GREETINGS:
            found = []
        else:
            found = find_wiki_pages(q, index)

                    
        
        new_files = [p for p in found if p not in loaded_pages]

        if new_files:
            names = [os.path.basename(p)[:-3] for p in new_files]
            print(f"\n[Loaded new sources: {', '.join(names)}]")
            context = load_context(new_files)
            user_message = f"[Wiki Context]\n{context}\n\n[Question]\n{q}"
        elif found:
            names = [os.path.basename(p)[:-3] for p in found]
            print(f"\n[Using already-loaded context: {', '.join(names)}]")
            user_message = q
        else:
            user_message = q

        ok, answer = ask_unsloth(user_message, history, api_key)
        print(f"\n{answer}\n")

        if ok:
            for p in new_files:
                loaded_pages.append(p)
            history.append({"role": "user", "content": user_message})
            history.append({"role": "assistant", "content": answer})