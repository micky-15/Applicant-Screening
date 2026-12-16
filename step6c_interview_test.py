import json
import sys
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv
from livekit import agents
from livekit.agents import Agent, AgentServer, AgentSession, ConversationItemAddedEvent
from livekit.agents.llm import ChatMessage
from livekit.plugins import google

# The one test question. Later steps will read the questions from a file for each job.
QUESTION = "Tell me about a bug you found that others had missed. How did you find it, and what did you do?"

# What the interviewer is told to do. The AI handles the speaking; the question itself comes from the line above.
INSTRUCTIONS = (
    "You are a friendly, professional interviewer for a Software QA Engineer job. Speak in short, natural "
    "sentences and say one thing at a time. First say hello, say that you are an AI interviewer, and say that "
    f"this conversation is saved as a transcript. Then ask exactly this question: {QUESTION} "
    "Listen to the whole answer. You may ask one short follow-up question if the answer is unclear. "
    "Then thank the candidate, say the interview is finished, and do not discuss anything else."
)

load_dotenv()  # reads GOOGLE_API_KEY from .env
server = AgentServer()


# Runs once for every interview (in console mode: once, on your own computer)
@server.rtc_session()
async def interview(ctx: agents.JobContext):
    transcript = []
    # The room name is in the file name, so a transcript can be matched to its video in Interview_recordings
    file = Path("Interview_transcripts") / f"{datetime.now():%Y-%m-%d_%H-%M-%S}_{ctx.room.name}.json"
    file.parent.mkdir(exist_ok=True)

    # The AI that listens and speaks in one go (Gemini Live, using your GOOGLE_API_KEY)
    session = AgentSession(llm=google.realtime.RealtimeModel(voice="Puck"))

    # Every time someone finishes a sentence, add it to the transcript and save the file again,
    # so nothing is lost if the program stops half way
    @session.on("conversation_item_added")
    def save_transcript(event: ConversationItemAddedEvent):
        if isinstance(event.item, ChatMessage) and event.item.text_content:
            speaker = "interviewer" if event.item.role == "assistant" else "candidate"
            transcript.append({"speaker": speaker, "text": event.item.text_content})
            file.write_text(json.dumps(transcript, indent=2, ensure_ascii=False), encoding="utf-8")

    await session.start(agent=Agent(instructions=INSTRUCTIONS), room=ctx.room)
    await session.generate_reply(instructions="Start the interview now.")


if __name__ == "__main__":
    if len(sys.argv) == 1:  # started without a mode (such as the Run button): talk through your microphone
        sys.argv.append("console")
    agents.cli.run_app(server)
