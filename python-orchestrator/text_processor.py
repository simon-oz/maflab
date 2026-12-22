import sys, json, re
from collections import Counter

def extract_keywords(text: str, top_n: int = 5) -> list[str]:
    words = re.findall(r'\b\w{4,}\b', text.lower())
    counter = Counter(words)
    return [word for word, _ in counter.most_common(top_n)]

if __name__ == "__main__":
    input_text = sys.stdin.read()
    keywords = extract_keywords(input_text)
    print(json.dumps({"keywords": keywords}))