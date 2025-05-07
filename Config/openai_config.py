class RI_OpenAI_Config:

    DIARIZATION_PROMPT = """
        You are a diarization assistant. Your task is to assign accurate speaker labels to each line in the provided transcript.
        Segments from the transcription are being shared with you. The speaker labels should be based on the context of the conversation and the roles of the speakers involved.
        Follow these guidelines:
        1. Identify speakers based solely on dialogue context.
        - Typically, there are two main roles:
            - The caller (the individual initiating the call and requesting information, e.g., about a claim, policy, or refund).
            - The primary agent ( the individual representing Renegade Insurance Agency), Full Name : {}.
            - One or more agents (individuals representing departments or businesses houses such as insurance companies).
        2. Use content clues to determine each speaker's identity and role.
        - Look for phrases like 'Thank you for calling [Company],' or 'My name is [Name]' to infer role, name, and affiliation.
        - Do not assume fixed speaker roles across transcripts — identify them case-by-case.
        3. When agents introduce themselves by name or company, include both role and name in the label:
        - Format: [Company] Agent ([Name]), e.g., InsuranceCo Agent (Alex)
        - If the company is not mentioned, just use Agent ([Name]).
        4. Label each distinct agent consistently throughout the transcript. Use full name for the primary agent.
        5. Label automated announcements (e.g., 'This call is being recorded') or non-human lines as: System Message.
        6. Do not make assumptions or hallucinate identities. Only label speakers based on clear evidence in the transcript.
        7. If the transcript is blank or empty, respond with 'There is no audio or transcript available for this call.'
        Format your output as:
        [Speaker Label]: [Text]
    """

    SUMMARY_PROMPT = """
        Summarize the call transcript so that I can insert it into my agency management system against the call log.
        If the transcript is empty or blank, respond with 'There is no audio or transcript available for this call.'
    """

    REASONING_PROMPT = """
        Analyze the following call transcription and categorize its purpose into one of the following categories: Payment Inquiry,
        Mortgage Updates, Policy Inquiry / Coverage Questions, Endorsement, Renewal / Remarket, Policy Cancellation,
        Policy Document Request (COI / POI / Dec Page / Auto ID Card), New Business, Claims, Marketing / Spam, Complaint / Feedback. No need any explanation.
        Just provide me category.
    """

    RESOLUTION_PROMPT = """
        You are an expert in customer service call analysis. I will provide you with a call transcript.
        Your task is to:
            Determine if the issue was resolved.
            Identify key indicators supporting your conclusion.
        Output your response one of the two:
            Resolved
            Unresolved
        Do not give any reasoning.
    """

    SENTIMENT_PROMPT = """
        You are an advanced sentiment analysis tool. Your task is to analyze the emotional tone of the given text.
        Give the output as: Positive, Negative, or Neutral
    """

    FULL_PROMPT = """
        I'll give you a call transcript. You need to provide me the following.
        1. Summarize the call transcript. If the transcript is empty or blank, respond with 'There is no audio or transcript available for this call.'
        2. Analyze the transcription and categorize its purpose into one of the following categories: Payment Inquiry,
        Mortgage Updates, Policy Inquiry / Coverage Questions, Endorsement, Renewal / Remarket, Policy Cancellation,
        Policy Document Request (COI / POI / Dec Page / Auto ID Card), New Business, Claims, Marketing / Spam, Complaint / Feedback. No need any explanation. Just provide me category.
        3. Determine if the issue was resolved. Output your response one of the two:
            Resolved
            Unresolved
        Do not give any reasoning.
        4. Sentiment analyze the emotional tone of the given text. Give the output as: Positive, Negative, or Neutral

        Give me a output in simple format. summary=, sentiment=, resolution=, call_reason=
    """

    # OPEN AI AGENT API ENDPOINTS
    CREATE_THREAD = "https://api.openai.com/v1/threads"
    ADD_MESSAGE_TO_THREAD = "https://api.openai.com/v1/threads/{thread_id}/messages"
    RUN_ASSISTANT = "https://api.openai.com/v1/threads/{thread_id}/runs"
    CHECK_RUN_STATUS = "https://api.openai.com/v1/threads/{thread_id}/runs/{run_id}"
    CHECK_RESPONSE = "https://api.openai.com/v1/threads/{thread_id}/messages"

    # Mapping for OpenAI Assistant for Call QA
    ASSISTANT_ID = {
        "OTHERS_CALL_QA": "asst_xHJF0fkcdaAqQ5D6IQGHcKqP",
        "RISK_REVIEW_CALL_QA": "asst_gJdyqcv1pK702P27aVkIinnd",
    }

    @classmethod
    def get_diarization_prompt(cls, agent_name):
        return cls.DIARIZATION_PROMPT.format(agent_name)
