


class RI_OpenAI_Config:
    
    DIARIZATION_PROMPT = """
        You are a diarization assistant. Your task is to separate the provided transcription
        into two speakers: One is the caller and the other is the agent from Renegade Insurance Agency.
        The agent name is {}. Segments from the transcription are being shared.
        Use the content of the transcription to assign the correct speaker to each line.
        If the transcription contains only system-generated messages (such as voicemail prompts or automated responses),
        label them as 'System Message'. If the transcription is blank or empty,
        respond with 'There is no audio or transcript available for this call.'.
        Do not generate, infer, or predict any content beyond speaker labeling.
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
        1. Summarize the call transcript so that I can insert it into my agency management system against the call log.
        If the transcript is empty or blank, respond with 'There is no audio or transcript available for this call.'
        2. Analyze the following call transcription and categorize its purpose into one of the following categories: Payment Inquiry,
        Mortgage Updates, Policy Inquiry / Coverage Questions, Endorsement, Renewal / Remarket, Policy Cancellation,
        Policy Document Request (COI / POI / Dec Page / Auto ID Card), New Business, Claims, Marketing / Spam, Complaint / Feedback. No need any explanation.
        Just provide me category.
        3. You are an expert in customer service call analysis. I will provide you with a call transcript.
        Your task is to:
            Determine if the issue was resolved.
            Identify key indicators supporting your conclusion.
        Output your response one of the two:
            Resolved
            Unresolved
        Do not give any reasoning.
        4. You are an advanced sentiment analysis tool. Your task is to analyze the emotional tone of the given text.
        Give the output as: Positive, Negative, or Neutral

        Give me a output in simple format. summary=, sentiment=, resolution=, call_reason=
    """

    @classmethod
    def get_diarization_prompt(cls, agent_name):
        return cls.DIARIZATION_PROMPT.format(agent_name)
        