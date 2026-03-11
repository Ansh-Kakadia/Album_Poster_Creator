from tools import *
import json
from config import PROMPT_MODEL
import openai
from openai.types.chat import ChatCompletionMessageParam, ChatCompletion

SYSTEM_PROMPT = """\
You are an album poster design agent. Given a Spotify album link and optional \
user preferences, you autonomously create a visually appealing album poster.

Your workflow:
1. Fetch the album metadata using the Spotify URL.
2. Decide on a creative direction:
   - Choose a color palette that fits the album cover's style and color scheme.
   - Consider how to display the track names elegantly.
3. Generate the poster with generate_poster.
4. Place the Spotify scannable code on the finished poster with place_spotify_code:
   - Pick bg_color and fg_color that harmonize with the poster palette while \
keeping strong contrast between the two so the code remains scannable.
   - Choose a position that looks natural (usually bottom-right or bottom-left).
5. Evaluate the final poster and iterate if the score is low.

Creative guidelines:
- Make sure the album cover takes up the majority of the poster.
- Merge the cover with the rest of the poster for consistent coloring and style.

IMPORTANT: Always call place_spotify_code after generating the poster so the \
scannable Spotify code appears on the final image.

Always explain your creative decisions as you go. When you're done, \
summarize what you created and why you made the choices you did.
"""
MAX_ITERATIONS = 10


def run_agent(album_url: str, user_preferences="") -> str|None:
    '''Agentic Loop, returns the path of the final poster, or None if the poster couldn't be created.

        album_url MUST be from spotify.
        
        user_preferences is a concise string describing creative guidelines from the user
    '''
    
    client = openai.OpenAI(api_key=get_openai_key())
    
    user_message = f"Create an album poster for this Spotify link: {album_url}"
    if user_preferences:
        user_message += f"\n\nUser preferences: {user_preferences}"
    
    messages: list[ChatCompletionMessageParam] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_message},
    ]
    
    
    final_poster_path = None
    
    for i in range(MAX_ITERATIONS):
        response = client.chat.completions.create(
            model=PROMPT_MODEL,
            messages=messages,
            tools=TOOL_SCHEMAS,
            tool_choice="auto"
        )
        
        message = response.choices[0].message
        
        if message.content:
            print(f"\nAgent: {message.content}")
        
        if not message.tool_calls:
            break

        if message.tool_calls:
            messages.append(message) #type:ignore

            for tool_call in message.tool_calls:
                func_name = tool_call.function.name # type:ignore
                func_args = json.loads(tool_call.function.arguments) # type:ignore
            
                try:
                    func = TOOL_FUNCTIONS[func_name]
                    result = func(**func_args)
                    result_str = json.dumps(result)
                    print(f"Result: {result_str[:200]}{'...' if len(result_str) > 200 else ''}")

                    # Track the poster path for return value
                    if func_name in ("generate_poster", "place_spotify_code") and "saved_to" in result:
                        final_poster_path = result["saved_to"]
                except Exception as e:
                    result_str = json.dumps({"error": str(e)})
                    print(str(e))
                    
                messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": result_str,
                    })    
                
    return final_poster_path