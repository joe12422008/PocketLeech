
# PocketLeech: Project Realities & Engineering Hurdles

### 1. The Fine-Tuning vs. Retrieval Decision
* Scraped 3,328 PokeMMO ShoutWiki pages into local Markdown.
* Bypassed weight fine-tuning: static weights hallucinate dynamic economy, payouts, and spawn rates. Local RAG keeps grounding deterministic and instantly updatable.

### 2. The 120-Second Timeout Trap
* Gemma 4 hit runaway reasoning loops on complex battle rosters, tripping the 120s HTTP timeout.
* Fixed by forcing `enable_thinking: False`, capping `max_tokens: 1536`, and locking sampling parameters.

### 3. The Grounding Paradox (Hallucination vs. Refusal)
* Rigid prompt: 100% wiki reliance caused the model to refuse basic Pokémon type-matchup questions.
* Solution: Split prompt architecture—strict wiki verification for PokeMMO specifics (locations, rebattle payouts), built-in model weights for general battle mechanics.

### 4. Search Bottlenecks & Keyword Drift
* Pure keyword/fuzzy matching has blind spots: asking for late-game EXP farming matched "Ether" (hidden items) instead of grinding routes.
* Hardened with alias dictionaries, length-sensitive `difflib` cutoffs, and conversational greeting interceptors (preventing "hello" -> "Shellos").

### 5. Division of Labor: Developer vs. AI
* Developer: Architecture decisions, data scraping pipelines, CLI ergonomics (`leech.bat`, regex cleaning), and real gameplay edge-case stress testing.
* AI Collaborator: Diagnosing API Monitor network traces, regex pattern design, and rapid troubleshooting of model generation parameters.
  
  I enjoyed the project because it taught be the cold hard reality of scraping information and trying to organize it. Going back and forth cleaning specific context and then missing tables so the .md files came out super scuff but overall that part wasnt as bad. The bot file was completely out of my scope and needed alot of fine tuning trial and error. Overall i want to continue to see what else I can add or remove or take the shell of this project and apply it to other things. I learned alot and the dooming path of actually to learn all this in the future without an LLM holding my hand is enough to make me shit my pants but also exciting cause it opens up so many possibilities and creativity. 
