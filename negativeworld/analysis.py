import re
from datetime import datetime, timezone

from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer


def analyze_comments(comments, player, cutoff, now, threshold=-0.05):
    analyzer = SentimentIntensityAnalyzer()
    mention = re.compile(rf"\b{re.escape(player)}\b", re.IGNORECASE)
    results = []
    seen = set()
    for comment in comments:
        comment_id = str(comment["id"])
        created = float(comment["created_utc"])
        body = comment["body"]
        if comment_id in seen or not cutoff.timestamp() <= created <= now.timestamp():
            continue
        seen.add(comment_id)
        if body in ("[removed]", "[deleted]") or not mention.search(body):
            continue
        sentences = re.split(r"(?<=[.!?])\s+|\n+", body)
        relevant_text = " ".join(sentence for sentence in sentences if mention.search(sentence))
        compound = analyzer.polarity_scores(relevant_text)["compound"]
        sentiment = "negative" if compound <= threshold else "positive" if compound >= 0.05 else "neutral"
        permalink = comment.get("permalink", "")
        if permalink.startswith("/"):
            permalink = "https://www.reddit.com" + permalink
        results.append({
            "id": comment_id,
            "created_utc": datetime.fromtimestamp(created, timezone.utc).isoformat(),
            "body": body,
            "analyzed_text": relevant_text,
            "compound": compound,
            "sentiment": sentiment,
            "permalink": permalink,
        })
    return sorted(results, key=lambda row: row["compound"])
