import httpx

LEETCODE_GRAPHQL_URL = "https://leetcode.com/graphql"
LIST_QUERY = """
query problemList {
  problemsetQuestionListV2(categorySlug: "", limit: 4000, skip: 0, filters: {}) {
    questions { questionFrontendId titleSlug title difficulty }
  }
}
"""
DETAIL_QUERY = """
query questionData($titleSlug: String!) {
  question($titleSlug: String!) {
    questionFrontendId title titleSlug content difficulty exampleTestcases
    constraints topicTags { name }
  }
}
"""


async def fetch_problem(problem_number: int) -> dict:
    headers = {
        "Content-Type": "application/json",
        "User-Agent": "LeetAI educational application/0.2",
    }
    async with httpx.AsyncClient(timeout=30, headers=headers) as client:
        listing = await client.post(LEETCODE_GRAPHQL_URL, json={"query": LIST_QUERY})
        listing.raise_for_status()
        payload = listing.json()
        if payload.get("errors"):
            raise RuntimeError(payload["errors"][0].get("message", "LeetCode query failed"))
        questions = payload.get("data", {}).get("problemsetQuestionListV2", {}).get("questions", [])
        match = next(
            (item for item in questions
             if str(item.get("questionFrontendId")) == str(problem_number)),
            None,
        )
        if not match:
            raise ValueError(f"LeetCode problem #{problem_number} was not found.")
        detail = await client.post(
            LEETCODE_GRAPHQL_URL,
            json={"query": DETAIL_QUERY, "variables": {"titleSlug": match["titleSlug"]}},
        )
        detail.raise_for_status()
        result = detail.json()
        if result.get("errors"):
            raise RuntimeError(result["errors"][0].get("message", "LeetCode detail query failed"))
        question = result.get("data", {}).get("question")
        if not question:
            raise ValueError(f"LeetCode returned no details for problem #{problem_number}.")
        return question
