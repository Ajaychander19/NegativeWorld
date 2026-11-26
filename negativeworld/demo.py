from datetime import timedelta


def demo_comments(now):
    texts = [
        "Dalot was terrible today. His defending was awful.",
        "Dalot was excellent today!",
        "Dalot started at right back.",
        "Dalot was not bad today.",
        "The result was terrible. Dalot was excellent though!",
        "The midfield was terrible today.",
    ]
    comments = [
        {"id": f"demo-{index}", "created_utc": (now - timedelta(hours=index + 1)).timestamp(),
         "body": text, "permalink": ""}
        for index, text in enumerate(texts)
    ]
    comments.append({"id": "demo-old", "created_utc": (now - timedelta(days=8)).timestamp(),
                     "body": "Dalot was terrible last week.", "permalink": ""})
    return comments
