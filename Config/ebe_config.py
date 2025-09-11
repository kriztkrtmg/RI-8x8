class RI_EightByEight_Config:

    BASE_URL = "https://api.8x8.com"
    AUTH_ENDPOINT = "oauth/v2/token"
    ANALYTICS_ENDPOINT = "analytics/cc/v7/historical-metrics/detailed-reports"

    # Work API Configuration
    WORK_AUTH_ENDPOINT = "analytics/work/v1/oauth/token"
    WORK_ANALYTICS_ENDPOINT = "analytics/work/v2/call-records"
    WORK_PBX_ID = "renegadeinsurance"

    INTERACTION_TYPE = "detailed-reports-interaction-details"
    INTERACTION_TITLE = "Interaction Details"

    SURVEY_TYPE = "detailed-reports-survey"
    SURVEY_TITLE = "Survey Details"

    TIME_ZONE = "America/New_York"
    DATA_SIZE = "data?size=1000"

    RECORDING_LINK_ENDPOINT = "https://qm-us-phoenix.8x8.com/#/search?guid="
    RECORDING_OBJECT_CONTENT_ENDPOINT = "storage/us-west/v3/objects"
    PHONE_RECORDING_FILTER = "?filter=type==callcenterrecording;callId=="
    VOICEMAIL_RECORDING_FILTER = "?filter=type==callcentervoicemail;callId=="
    WORK_RECORDING_FILTER = "?filter=type==callrecording;callId=="

    TOKEN_VALIDATE_EXCEPTION = (
        "Token generation failed: Missing access_token or expires_in."
    )
    ANALYTICS_RESPONSE_EXCEPTION = "Error: Response did not contain an ID."

    INTERACTION_METRICS = [
        "agentNotes",
        "channelId",
        "channelName",
        "creationTime",
        "customerName",
        "direction",
        "destination",
        "externalTransactionData",
        "finishedTime",
        "interactionId",
        "interactionType",
        "mediaType",
        "origination",
        "outboundPhoneCode",
        "outcome",
        "participantName",
        "participantOfferAction",
        "participantHandlingDuration",
        "queueName",
        "transactionId",
        "wrapUpCodeText",
    ]

    INTERACTION_FILTER_QUERY = [
        {"field": "outcome", "operator": "not-in", "value": ["queued"]}
    ]

    # Work API Metrics
    WORK_INTERACTION_METRICS = [
        "callId",
        "startTime",
        "disconnectedTime",
        "talkTime",
        "caller",
        "callee",
        "callerName",
        "calleeName",
        "direction",
        "answered",
        "abandoned",
        "missed",
        "sipCallId",
    ]

    SURVEY_METRICS = ["interactionIds", "questionId", "answerDigit"]

    # Dictionary Mapping to Call_Log__c Object fields
    KEY_MAPPING = {
        # Fields Mapping to Call_Log__c Object directly from 8x8 Response
        "agentNotes": "Agent_Notes__c",
        "channelId": "Channel_Id__c",
        "channelName": "Channel_Name__c",
        "customerName": "Customer_Name__c",
        "direction": "Direction__c",
        "interactionId": "Interaction_Id__c",
        "interactionType": "Interaction_Type__c",
        "mediaType": "Media_Type__c",
        "outboundPhoneCode": "Outbound_Phone_Code__c",
        "outcome": "Outcome__c",
        "queueName": "Queue_Name__c",
        "creationTime": "Interaction_Creation_Time__c",
        "finishedTime": "Interaction_Finished_Time__c",
        "transactionId": "Transaction_Id__c",
        "wrapUpCodeText": "Call_Reason__c",
        # Fields Mapping to Call_Log__c Object after processing from 8x8 Response
        "source": "Source__c",
        "lastStage": "Last_Stage__c",
        "agentNames": "Agent_Names__c",
        "agentOfferActions": "Offer_Action__c",
        "participantHandlingDuration": "Duration__c",
        "durationInSeconds": "Duration_In_Seconds__c",
        "customerNumber": "Customer_Number__c",
        "results": "CSAT_Score__c",
        "recordingLink": "Call_Recording_Link__c",
        "accountId": "Account__c",
        "policyId": "Policy__c",
        "taskId": "Task_Id__c",
        "callPurpose": "Call_Purpose__c",
    }

    # Work API Field Mapping
    WORK_KEY_MAPPING = {
        # Direct mappings from Work API
        "callId": "Interaction_Id__c",
        "startTime": "Interaction_Creation_Time__c",
        "disconnectedTime": "Interaction_Finished_Time__c",
        "direction": "Direction__c",
        "sipCallId": "SIP_Call_Id__c",
        # Processed fields
        "channelId": "Channel_Id__c",
        "channelName": "Channel_Name__c",
        "outcome": "Outcome__c",
        "source": "Source__c",
        "mediaType": "Media_Type__c",
        "agentNames": "Agent_Names__c",
        "customerName": "Customer_Name__c",
        "customerNumber": "Customer_Number__c",
        "duration": "Duration__c",
        "durationInSeconds": "Duration_In_Seconds__c",
        "callRecordingLink": "Call_Recording_Link__c",
        "diarizationSpeakers": "Diarization_Speakers__c",
    }

    # List of Survey Search Query
    SURVEY_SEARCH_QUERY = [
        {"field": "questionId", "operator": "in", "value": ["4"]},
        {"field": "answerType", "operator": "in", "value": ["valid"]},
        {
            "field": "answerDigit",
            "operator": "in",
            "value": ["1", "2", "3", "4", "5", "6", "7", "8", "9"],
        },
    ]
