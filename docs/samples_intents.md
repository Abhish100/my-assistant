# Sample utterances for NLU tuning

| Utterance | Intent | Entities |
|---|---:|---|
| Play the song Believer from my downloads | play_music | song_name=Believer |
| Play Yesterday | play_music | song_name=Yesterday |
| Listen to Bohemian Rhapsody | play_music | song_name=Bohemian Rhapsody |
| Play some music | play_music | {} |
| Play the next song | play_music | {} |
| Add meeting with Ravi tomorrow at 3 PM | add_event | title=meeting with Ravi; date=tomorrow; time=15:00 |
| Schedule Dentist appointment on 2025-11-05 at 09:00 | add_event | title=Dentist appointment; date=2025-11-05; time=09:00 |
| Create event "Project Review" on 2025-11-20 | add_event | title=Project Review; date=2025-11-20 |
| Set a reminder for mom's birthday on 2025-12-01 | add_event | title=reminder for mom's birthday; date=2025-12-01 |
| What's on today? | list_events | date=today |
| Show my agenda for tomorrow | list_events | date=tomorrow |
| List events on 2025-11-11 | list_events | date=2025-11-11 |
| Delete event 1234 | delete_event | event_id=1234 |
| What's the weather in London? | weather | city=London |
| Weather for Paris | weather | city=Paris |
| Tell me the weather | weather | {} |
| Search web for Vexa voice assistant | web_search | query=Vexa voice assistant |
| Find news about space exploration | news | query=space exploration |
| Stop | stop | {} |
| Pause music | stop | {} |
| Resume playback | resume | {} |
| Open Spotify | open_app | app_name=Spotify |
| Launch calculator | open_app | app_name=calculator |
| How are you? | chit_chat | {} |
| Tell me a joke | chit_chat | {} |
| Read latest headlines | news | {} |
| Play my workout playlist | play_music | song_name=workout playlist |
| Play track number 3 | play_music | song_index=3 |
| Add event "Call with John" at 14:00 | add_event | title=Call with John; time=14:00 |
| Schedule lunch with Sara next Friday | add_event | title=lunch with Sara; date=next friday |
| What's on my calendar this week? | list_events | date=this_week |
| Set alarm for 06:30 tomorrow | add_event | title=alarm; date=tomorrow; time=06:30 |
| Show me events on 2026-01-01 | list_events | date=2026-01-01 |
| Play the Beatles | play_music | song_name=Beatles |
| Find recipe for pancakes | web_search | query=recipe pancakes |
| Translate 'hello' to Spanish | web_search | query=translate hello to Spanish |
| What's 2 plus 2? | calculator | {} |
| Read my messages | open_app | app_name=messages |
| Stop listening | stop | {} |
| Exit assistant | exit | {} |