import os
import json
import httpx
from Config.ebe_config import RI_EightByEight_Config
from Services.ebeTokenService import EBETokenServiceClass


class EBERecordingServiceClass:

    def __init__(self):
        self.get_id_endpoint_phone = (
            f"{RI_EightByEight_Config.BASE_URL}/"
            f"{RI_EightByEight_Config.RECORDING_OBJECT_CONTENT_ENDPOINT}"
            f"{RI_EightByEight_Config.PHONE_RECORDING_FILTER}"
        )
        self.get_id_endpoint_voicemail = (
            f"{RI_EightByEight_Config.BASE_URL}/"
            f"{RI_EightByEight_Config.RECORDING_OBJECT_CONTENT_ENDPOINT}"
            f"{RI_EightByEight_Config.VOICEMAIL_RECORDING_FILTER}"
        )
        self.get_id_endpoint_work = (
            f"{RI_EightByEight_Config.BASE_URL}/"
            f"{RI_EightByEight_Config.RECORDING_OBJECT_CONTENT_ENDPOINT}"
            f"{RI_EightByEight_Config.WORK_RECORDING_FILTER}"
        )
        self.token_class = EBETokenServiceClass()

        self.file_dir = os.path.dirname(os.path.realpath(__file__))
        self.root_dir = os.path.dirname(os.path.realpath(self.file_dir))
        self.agent_map_file_path = os.path.join(
            self.root_dir, "Config", "agentMap.json"
        )

        with open(self.agent_map_file_path, "r") as map_file:
            self.agent_map = json.load(map_file)

    async def get_recording_object(self, full_url, interactionId):
        ebe_token = self.token_class.get_ebe_token()
        headers = {"Authorization": f"Bearer {ebe_token}"}
        async with httpx.AsyncClient() as client:
            response = await client.get(full_url, headers=headers)

        if response.status_code != 200:
            raise Exception(
                f"Failed to fetch recording object for interactionId : {interactionId}"
            )
        return response.json()

    def check_isSplitInteraction(self, content_list):
        # Check if interaction is call forwarded.
        tags = content_list[0].get("tags", [])
        return any(tag["key"] == "isSplitInteraction" for tag in tags)

    async def get_recording_object_info(
        self, interactionId, mediaType, source="ContactCenter"
    ):
        # If calls are forwarded, then we need to get recording metadata for each call legs.
        # These call legs have separate audio.
        # Later on we need to append all the diarized text into single text file.
        split_loops = ["A", "B", "C", "D", "E", "F"]

        if source == "Work":
            # Work API uses different recording filter
            full_url = f"{self.get_id_endpoint_work}{interactionId}"
        elif source == "ContactCenter":
            # ContactCenter API checks mediaType for endpoint selection
            if mediaType == "Phone":
                full_url = f"{self.get_id_endpoint_phone}{interactionId}"
            elif mediaType == "VoiceMail":
                full_url = f"{self.get_id_endpoint_voicemail}{interactionId}"
            else:
                return None
        else:
            return None

        response_data = await self.get_recording_object(full_url, interactionId)
        content_list = response_data.get("content", [])

        if not content_list:
            return None

        object_metalist = []
        if self.check_isSplitInteraction(content_list) and mediaType == "Phone":

            object_ids = []
            diarization_speakers = []
            object_id = content_list[0]["id"]
            agent_name = next(
                (
                    tag.get("value")
                    for tag in content_list[0].get("tags", [])
                    if tag["key"] == "agentName"
                ),
                None,
            )
            object_ids.append(object_id)
            diarization_speakers.append(agent_name)

            for loopValue in split_loops:
                appended_url = f"{full_url}_{loopValue}"
                appended_response_data = await self.get_recording_object(
                    appended_url, f"{interactionId}_{loopValue}"
                )
                appended_content_list = appended_response_data.get("content", [])

                if appended_content_list:
                    object_ids.append(appended_content_list[0]["id"])

                    agent_id = None
                    agent_name = None
                    for tag in appended_content_list[0].get("tags", []):
                        if tag["key"] == "agentId":
                            agent_id = self.agent_map.get(tag.get("value"))
                        elif tag["key"] == "agentName":
                            agent_name = tag.get("value")
                    diarization_speakers.append(agent_id or agent_name)
                else:
                    break

            object_metalist.extend(
                [", ".join(object_ids), ", ".join(diarization_speakers)]
            )
        elif mediaType == "VoiceMail":
            object_id = content_list[0]["id"]
            object_metalist.extend([object_id, "Speaker"])
        else:
            object_id = content_list[0]["id"]
            agent_name = next(
                (
                    tag.get("value")
                    for tag in content_list[0].get("tags", [])
                    if tag["key"] == "agentName"
                ),
                None,
            )
            object_metalist.extend([object_id, agent_name])

        return object_metalist
