from tools import *
import json
from config import PROMPT_MODEL
import openai
from openai.types.chat import ChatCompletionMessageParam, ChatCompletion

SYSTEM_PROMPT = """\
You are an album poster design agent. Given a Spotify album link and optional \
user preferences, you autonomously create a visually appealing album poster.

Your workflow:
1. Fetch the album metadata using the Spotify URL
2. Download the original album cover
3. Fetch the Spotify scannable code
4. Decide on a creative direction:
   - Choose a color palette that fits the album's cover's style and color scheme
   - Consider ways to display the track names and scannable spotify code
5. Evaluate the result and iterate if needed

Creative guidelines:
- Make sure the album cover takes up the majority of the poster
- Merge the cover with the rest of the poster to create consistant coloring and style

IMPORTANT: Make sure the shape of the spotify scannable code is preserved so it will scan on the final poster. The color may change.

Always explain your creative decisions as you go. When you're done, \
summarize what you created and why you made the choices you did.
"""
MAX_ITERATIONS = 2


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
                    if func_name == "build_poster" and "saved_to" in result:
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