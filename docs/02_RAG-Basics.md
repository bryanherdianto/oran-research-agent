# RAG Basics

> [!NOTE]
> **STATUS**: `COMPLETED`  
> **DEADLINE**: `2026/01/16 14.00`

## References

- [An Empirical Study of Catastrophic Forgetting in Large Language Models During Continual Fine-tuning](https://arxiv.org/abs/2308.08747)
- [Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks](https://arxiv.org/abs/2005.11401)
- [MA-RAG: Multi-Agent Retrieval-Augmented Generation via Collaborative Chain-of-Thought Reasoning](https://arxiv.org/abs/2505.20096)
- [DynamicRAG: Leveraging Outputs of Large Language Model as Feedback for Dynamic Reranking in Retrieval-Augmented Generation](https://arxiv.org/abs/2505.07233)
- [HopRAG: Multi-Hop Reasoning for Logic-Aware Retrieval-Augmented Generation](https://arxiv.org/abs/2502.12442)
- [Enhancing Financial RAG with Agentic AI and Multi-HyDE: A Novel Approach to Knowledge Retrieval and Hallucination Reduction](https://arxiv.org/abs/2509.16369)
- [RAG Meets Temporal Graphs: Time-Sensitive Modeling and Retrieval for Evolving Knowledge](https://arxiv.org/abs/2510.13590)
- [Long-Context LLMs Meet RAG: Overcoming Challenges for Long Inputs in RAG](https://arxiv.org/abs/2410.05983)
- [Human-in-the-Loop Systems for Adaptive Learning Using Generative AI](https://arxiv.org/abs/2508.11062)
- [When Bias Pretends to Be Truth: How Spurious Correlations Undermine Hallucination Detection in LLMs](https://arxiv.org/abs/2511.07318)
- [RAFT: Adapting Language Model to Domain Specific RAG](https://arxiv.org/abs/2403.10131)

## Table of Contents

- [Motivation for RAG](#motivation-for-rag)
  - [Hallucination in LLMs](#hallucination-in-llms)
  - [Knowledge Cutoff and Static Parameters](#knowledge-cutoff-and-static-parameters)
  - [Cost and Infeasibility of Continuous Fine-Tuning](#cost-and-infeasibility-of-continuous-fine-tuning)
  - [Need for Grounded Generation](#need-for-grounded-generation)
- [What is Retrieval-Augmented Generation](#what-is-retrieval-augmented-generation)
  - [Definition of RAG](#definition-of-rag)
  - [High-Level Architecture](#high-level-architecture)
  - [Separating Knowledge from Thinking](#separating-knowledge-from-thinking)
  - [RAG: Combining Two Types of AI](#rag-combining-two-types-of-ai)
- [Core Components of RAG](#core-components-of-rag)
  - [Retriever](#retriever)
  - [Knowledge Store](#knowledge-store)
  - [Generator](#generator)
  - [Orchestration Layer](#orchestration-layer)
  - [Optional Re-Ranker](#optional-re-ranker)
- [Retrieval Paradigms](#retrieval-paradigms)
  - [Sparse Retrieval (BM25)](#sparse-retrieval-bm25)
  - [Dense Retrieval (Embeddings)](#dense-retrieval-embeddings)
  - [Hybrid Retrieval](#hybrid-retrieval)
  - [Multi-Hop Retrieval](#multi-hop-retrieval)
  - [Query Rewriting and Expansion](#query-rewriting-and-expansion)
- [Knowledge Representation](#knowledge-representation)
  - [Chunking Strategies (Semantic vs Structural)](#chunking-strategies-semantic-vs-structural)
  - [Embeddings and Vector Spaces](#embeddings-and-vector-spaces)
  - [Metadata and Filters](#metadata-and-filters)
  - [Versioned Knowledge Bases](#versioned-knowledge-bases)
- [Generation with Retrieved Context](#generation-with-retrieved-context)
  - [Context Window Constraints](#context-window-constraints)
  - [Prompt Composition Strategies](#prompt-composition-strategies)
  - [Citation-Aware Prompting](#citation-aware-prompting)
  - [Faithfulness vs Fluency Trade-Off](#faithfulness-vs-fluency-trade-off)
- [Evaluation Dimensions](#evaluation-dimensions)
  - [Retrieval Quality](#retrieval-quality)
  - [Answer Faithfulness](#answer-faithfulness)
  - [Grounding Accuracy](#grounding-accuracy)
  - [Latency and Cost](#latency-and-cost)
  - [Human-in-the-Loop Evaluation](#human-in-the-loop-evaluation)
- [Limitations and Failure Modes](#limitations-and-failure-modes)
  - [Retrieval Misses](#retrieval-misses)
  - [Context Dilution](#context-dilution)
  - [Over-Reliance on Top-K Documents](#over-reliance-on-top-k-documents)
  - [Spurious Correlations](#spurious-correlations)
- [RAG vs Fine-Tuning](#rag-vs-fine-tuning)
  - [Knowledge Update Cost](#knowledge-update-cost)
  - [Interpretability](#interpretability)
  - [Deployment Trade-Offs](#deployment-trade-offs)
  - [Hybrid Approaches](#hybrid-approaches)

## Motivation for RAG

Retrieval-Augmented Generation, or RAG, was created to fix common problems with how Large Language Models handle information. While these models are great at thinking and reasoning, they are not designed to work like a traditional database.

### Hallucination in LLMs

As we saw in the previous note, hallucination happens when a model gives an answer that looks correct but is actually made up. Because models work by guessing the next most likely word, they focus on making the text sound believable instead of making sure it is strictly true. If a model does not know an answer, it often makes something up rather than admitting it is unsure. RAG fixes this by giving the model actual facts to look at while it works. This changes its job from trying to remember old information to simply summarizing the new facts provided to it.

### Knowledge Cutoff and Static Parameters

Another problem is that these models are frozen in time because their knowledge ends the moment their training stops. If a model finished training in early 2023, it will not know about anything that happened after that date. Updating a model by retraining it is very slow and costs a lot of money, which makes it hard to keep up with new information. RAG solves this by separating the part of the AI that thinks from the part that holds information, allowing you to update the data instantly without needing to change the model itself.

### Cost and Infeasibility of Continuous Fine-Tuning

Retraining a model directly can sometimes cause it to forget basic skills like math or coding, which is a big risk for complex systems. RAG is much better because you are just adding information to a search system rather than trying to teach the model new things directly. This not only saves money on powerful computers but also makes it possible to update your data every single day without any downtime or loss of performance.

### Need for Grounded Generation

Finally, RAG provides something called grounding, which ensures that the model's answers are based on real and verifiable sources. In important fields like law or medicine, an answer is only useful if you can prove where it came from. RAG makes the process much easier to trust because you can see exactly which documents the AI used to create its answer. If the answer is wrong, you can check the search results instead of trying to figure out the complex math inside the model.

## What is Retrieval-Augmented Generation

### Definition of RAG

RAG is a special technique that makes AI models more accurate by looking up real facts before they give an answer. It works by combining the AI's original training with a separate and updated database of information. Instead of asking the AI to remember a fact, we ask it to read a specific document and answer based on that information.

### High-Level Architecture

This process happens in three simple steps. First, the system searches a database for documents that are related to the user's question. Next, these documents are added to the prompt along with the original question so the model has all the context it needs. Finally, the AI reads everything and writes a clear, factual response based only on those documents, acting more like a researcher than a database.

### Separating Knowledge from Thinking

This approach changes the role of the AI from being a database into being a thinker. Facts are stored in an external library that can be updated or changed at any time without needing to retrain the AI, while the AI acts as the brain that provides logic and understanding. It processes the information but does not have to memorize every single detail, which solves the problem of the AI being out of date because you can simply add today's news to the library for the AI to use immediately.

### RAG: Combining Two Types of AI

RAG also combines two different ways of building AI by taking the precision of old database systems and mixing it with the language skills of modern AI. Old systems were very precise but could break easily if things were not exact, while modern models understand human language well but can sometimes make things up. By bringing these two together, RAG creates a system that is both flexible and factual for everyday use.

## Core Components of RAG

### Retriever

The Retriever is the search engine of the RAG system. Its job is to find the most relevant pieces of information from a large collection of data based on the user's question. Instead of searching for exact keywords (like "cat" matching "cat"), modern retrievers use "semantic search" to find data with the same meaning, even if the words are different. For example, if you ask about "feline habits," the retriever understands this relates to "cats" and finds those documents. In technical terms, this is often called "dense retrieval," where both the question and the documents are turned into lists of numbers (vectors) that can be compared mathematically.

### Knowledge Store

The Knowledge Store is the library where all the external information is kept. In most RAG systems, this is not just a folder of files; it is usually a "Vector Database." Before any searching happens, your documents (like PDFs or text files) are broken into small pieces called "chunks." These chunks are then converted into vectors (long lists of numbers) and stored in the Knowledge Store. When the Retriever looks for information, it doesn't read the text directly; instead, it searches this database for vectors that are mathematically similar to the user's question.

### Generator

The Generator is the "brain" of the system, usually a Large Language Model (LLM) like GPT-4 or Claude. Once the Retriever finds the right data, it passes that information to the Generator. The Generator's job is to read the retrieved data and write a natural, human-like answer. It treats the retrieved text like an "open book" exam, combining the scattered facts into a single, clear response.

### Orchestration Layer

The Orchestration Layer is the "manager" that coordinates everything. It does not store data or write text itself; instead, it tells the other parts what to do and when. It receives the user's message, decides which tools or retrievers are needed, remembers past conversations, and ensures the data flows smoothly from the Retriever to the Generator.

![Multiple agents collaborating to solve a complex query](/assets/multi-agent.png)

In advanced systems, this layer can manage a multi-agent framework where different agents work together to handle complex or confusing questions. This collaboration helps the system reason through difficult problems more effectively.

### Optional Re-Ranker

![The Re-Ranker process where loosely related results are filtered](/assets/reranker.png)

Sometimes the Retriever pulls in documents that are only loosely related and not very helpful. The Re-Ranker acts as a quality control step between the Retriever and the Generator. It takes the top search results and examines them more closely to see how useful they actually are. It then filters out the irrelevant parts and reorders the best ones so the Generator receives only the highest quality information.

## Retrieval Paradigms

### Sparse Retrieval (BM25)

Sparse Retrieval is like a powerful, high-speed version of the classic "Ctrl+F" search. It works by matching the exact keywords in your question to the specific words found in documents. The most famous implementation is called **BM25** (Best Matching 25). Imagine searching for a book in a library by checking if the title contains the exact words "Harry" and "Potter." If a document mentions "The Boy Who Lived" but never explicitly uses the word "Harry," BM25 will miss it because it only looks for exact matches, not meanings. It is extremely fast and perfect for finding specific names, product codes, or technical terms that must match perfectly.

### Dense Retrieval (Embeddings)

Dense Retrieval is a modern, AI-powered searching method that focuses on **meaning** rather than just matching words. It converts your question and all documents into long lists of numbers called "vectors" (which act like coordinates on a giant map). If you ask for "feline grooming tips," Dense Retrieval understands that "feline" means "cat" and will find documents about washing cats, even if the word "feline" never appears. It acts like a librarian who recommends books based on the theme of your request. This is perfect for complex or vague questions but can sometimes struggle with precise numbers or IDs.

### Hybrid Retrieval

Hybrid Retrieval is the "best of both worlds" approach that combines Sparse and Dense retrieval to cover each other's blind spots. It runs two searches at the same time: one looking for exact keywords (BM25) and one looking for matching concepts (Dense). Then, it merges the results using a mathematical formula (often called Reciprocal Rank Fusion). This ensures that you don't miss a document just because you used a synonym, but you also don't get a random document that sounds philosophically similar but lacks the specific facts you need. Most professional RAG systems today use this method.

### Multi-Hop Retrieval

![Demo of Multi-Hop Retrieval](/assets/hopping-demo.png)

Multi-Hop Retrieval is used for complex detective work where the answer isn't in a single document. Imagine asking, "Who was the president of the US when the iPhone was invented?" To answer this, the system first needs to find a document saying "The iPhone was released in 2007" (Hop 1). Then, it takes that year "2007" and performs a second search for "US President in 2007" (Hop 2) to find "George W. Bush." Standard retrieval would fail here because no single document mentions both "iPhone" and "Bush" together. Multi-Hop allows the AI to step through the data logically to connect distant facts.

### Query Rewriting and Expansion

Query Rewriting is like having a smart assistant who fixes your question before asking the expert. Users often ask vague or incomplete questions like "What about the battery?" The system uses an LLM to rewrite this into a complete, searchable query like "What are the battery life specifications for the iPhone 15?" A popular technique here is HyDE (Hypothetical Document Embeddings), where the AI hallucinates a "perfect" fake answer to your question, and then searches for real documents that look like that fake answer. This helps bridge the gap between how a human speaks and how a database expects to be queried.

## Knowledge Representation

### Chunking Strategies (Semantic vs Structural)

Chunking is the process of breaking a large document (like a 50-page PDF) into smaller, bite-sized pieces so the AI can process them easily. **Structural Chunking** is like cutting a cake into equal square slices regardless of where the decorations are; it splits text at a set limit, like every 500 words. It is fast but risks cutting a sentence in half. **Semantic Chunking** is smarter; it acts like a chef separating a meal into distinct courses. It reads the text and only makes a cut when the topic changes, ensuring that a paragraph about "Pricing" stays together and doesn't get mixed with "Shipping." This prevents the AI from getting confused by disconnected thoughts.

### Embeddings and Vector Spaces

Computers cannot read words; they only understand numbers. Embeddings are a way to translate words into a list of numbers (coordinates) that place them on a giant map called a Vector Space. Think of this map like a supermarket. In a supermarket, "Milk" is placed on a shelf right next to "Cheese" because they are related (Dairy), even if the words don't sound alike. "Bread" is in a different aisle. In a Vector Space, the AI translates your question into coordinates and looks for documents that are "sitting nearby" on the map. This allows the system to understand that if you ask for "automobiles," you also want to see documents about "cars."

### Metadata and Filters

While embeddings find data based on meaning, Metadata finds data based on facts. Metadata is the label on the package, such as "Date: 2024," "Author: John," or "Category: Finance." Without metadata, searching for "latest news" is impossible because the AI doesn't know what "latest" means mathematically. Filters allow you to narrow down the search before or after looking at the content. It is exactly like shopping on Amazon: you type "Running Shoes" (Vector Search) but then you click the checkbox for "Under $100" and "Nike" (Metadata Filter) to get exactly what you want.

### Versioned Knowledge Bases

![Temporal Challenges in RAG](/assets/temporal-challenges-rag.png)

Knowledge isn't static; it changes over time. A Versioned Knowledge Base allows the system to remember what was true then versus what is true now. Without versioning, if you upload a new "Price List 2025," the AI might mix it up with "Price List 2024" and give you an average of the two, which is wrong. Versioning treats data like a time machine or "Git" for documents. It tags every piece of information with a valid timeframe, allowing the AI to answer questions like "What was our policy last year?" versus "What is it today?" without getting confused.

## Generation with Retrieved Context

### Context Window Constraints

Every AI model has a "Context Window," which is like a mental whiteboard with limited space. If the window size is 8,000 "tokens" (roughly 6,000 words), the model can only "see" that much text at once. If you try to feed it 100 pages of legal documents, the text literally spills off the board, and the model forgets the beginning before it reaches the end. Even with newer "Long Context" models that can read entire books, research shows they often get overwhelmed and miss details hidden in the middle. Therefore, RAG systems must carefully select only the most critical snippets to show the AI, rather than overwhelming it with the entire library.

### Prompt Composition Strategies

Once you have the relevant snippets, you can't just throw them at the AI randomly; you have to organize them. Prompt Composition is the art of arranging the "notes" for the AI so it pays attention to the right things. A famous phenomenon called "Lost in the Middle" shows that AIs are great at remembering the first thing you say and the last thing you say, but they tend to ignore the middle. To fix this, smart RAG systems use a "U-shaped" strategy: they put the most important documents at the very top and the very bottom of the prompt, hiding the less important details in the center where the AI is most likely to skim over them.

### Citation-Aware Prompting

Users need to know why the AI gave a specific answer. Citation-Aware Prompting is an instruction that forces the AI to act like a scholar writing a research paper. Instead of just saying "The sky is blue," the prompt orders the AI to say "The sky is blue [Source 1]." This is done by labeling every snippet of text we give the AI (e.g., "Source 1: NASA Report"). This builds trust because you can verify the fact yourself, and it reduces hallucinations because the AI is forced to look at the specific text to find the citation number, preventing it from making things up.

### Faithfulness vs Fluency Trade-Off

There is a constant tug-of-war in RAG between being **Faithful** (accurate) and being **Fluent** (natural-sounding). A Faithful answer sticks strictly to the provided text, but it can sometimes sound robotic or choppy. A Fluent answer sounds like a natural human conversation, but the AI might add polite phrases or transitional details that aren't technically in the source. This is where hallucinations can sneak in. Developers often tune the model's "Temperature," which is its creativity dial, to find the right balance: high enough to sound human, but low enough to stick strictly to the facts.

## Evaluation Dimensions

### Retrieval Quality

Retrieval Quality measures how good your system is at playing "Go Fish." It asks: did the AI find the specific documents that contain the answer? If you ask "What is the capital of France?", and the system retrieves a document about "Cooking in Paris" but not one mentioning "Paris is the capital," the Retrieval Quality is low. Common metrics used here are Precision (how much of what we found is useful) and Recall (how much of the useful stuff did we find). If the Retriever misses the critical document, the Generator has zero chance of answering correctly.

### Answer Faithfulness

Answer Faithfulness checks if the AI is acting like a strict reporter or a creative fiction writer. It measures whether the answer is derived only from the retrieved documents. If the documents say "The project failed," but the AI writes "The project was a huge success," the Faithfulness score is zero. This is crucial because an AI might know from its pre-training that "The sky is blue," but if the retrieved document says "In this fantasy world, the sky is green," a faithful RAG system must answer "Green."

### Grounding Accuracy

While Faithfulness checks if the AI followed the text, Grounding Accuracy checks if the specific evidence it cites is actually correct. It’s like a teacher checking your footnotes. If the AI says "Apples are healthy [Source 1]," but [Source 1] is actually an article about car tires, the Grounding Accuracy is bad. This dimension specifically tests the link between the claim and the citation, ensuring that users can trust the "Source" links provided in the answer.

### Latency and Cost

This dimension measures the "price" of the answer, both in time and money. Latency is how long the user stares at a loading spinner; in 2025 standards, anything over 2-3 seconds feels slow. Cost is calculated by how many "tokens" (words) you send to the AI. Since RAG involves reading huge amounts of extra text, specifically the retrieved documents, it is much more expensive than a simple chat. Developers must balance "Quality," such as reading 50 documents, vs. "Cost," such as reading only 5 documents.

### Human-in-the-Loop Evaluation

Automated scores are fast, but they miss nuance. Human-in-the-Loop (HITL) evaluation involves real experts reviewing the AI's answers to catch subtle errors that computers miss, such as sarcasm, tone, or dangerous advice. It usually works like a voting system: users click "Thumbs Up" or "Thumbs Down" on an answer. These votes are then fed back into the system to retrain it, creating a cycle where the AI gets smarter based on real human feedback.

## Limitations and Failure Modes

### Retrieval Misses

Retrieval Misses happen when the system fails to find the correct document, even though the answer exists in the database. It is like googling "Best pizza near me" and getting results for a city 500 miles away. This usually happens because of "Semantic Mismatch," where your question uses words (like "feline") that don't match the words in the document (like "cat"), or because the retrieval system is not smart enough to connect the dots. If the retriever misses the document, the AI has no choice but to say "I don't know" or, worse, make up a lie to fill the silence.

### Context Dilution

Context Dilution occurs when you give the AI too much information, and the useful facts get drowned out by the noise. It is often called the "Lost in the Middle" phenomenon. If you give an AI 20 documents to read, it tends to focus heavily on the first document and the last document, but it often forgets or ignores the ones in the middle. Adding more documents (increasing the context window) doesn't always make the AI smarter; often, it just dilutes the signal, making the AI confused and less accurate than if you had given it fewer, better documents.

### Over-Reliance on Top-K Documents

RAG systems are built to blindly trust the "Top K" results (e.g., the top 5 documents) found by the retriever. The limitation here is that the system assumes the top results are the best results, which is not always true. Sometimes, the 6th document holds the key to the answer, but the system cuts it off. Conversely, if the system is forced to always read the Top 5, but only 1 is relevant, the AI will try to "force" an answer using the 4 bad documents, leading to wrong conclusions. This blind spot creates a fragility where the AI is only as smart as the ranking algorithm's cutoff point.

### Spurious Correlations

Spurious Correlations are when the AI finds a pattern that isn't really there. For example, if every document mentioning "Steve Jobs" also mentions "Apple," the AI might start thinking that any document mentioning "Apple" (the fruit) must be about Steve Jobs. In RAG, this happens when the retriever pulls in a document that shares keywords with your question but has a totally different meaning. The AI sees the shared words, assumes there is a connection, and confidently writes a hallucinated answer based on a coincidence rather than a fact.

## RAG vs Fine-Tuning

### Knowledge Update Cost

When it comes to keeping an AI up-to-date, RAG is like a binder of loose-leaf notes, while Fine-Tuning is like printing a new textbook. If you use RAG and a fact changes (e.g., a new product price), you simply swap out one page in the binder (the database), which is nearly instant and costs almost nothing. In contrast, Fine-Tuning requires "retraining" the model to memorize the new fact, which is like re-printing the entire textbook every time one sentence changes. This makes Fine-Tuning incredibly expensive and slow for dynamic information, whereas RAG is the industry standard for data that changes frequently.

### Interpretability

Interpretability is about knowing why the AI gave a specific answer. RAG offers high interpretability because it is "open-book": the AI explicitly shows you the document it read to find the answer. You can verify the source immediately. Fine-Tuning, however, is a "black box." The AI answers from its own "memory" (the weights of its neural network), so if it gives a wrong answer, it is impossible to point to a specific document to see where it went wrong. You just have to trust that it "learned" correctly, which makes Fine-Tuning risky for regulated industries like law or finance.

### Deployment Trade-Offs

When you deploy these systems to real users, you face a trade-off between Latency (speed) and Compute Cost. A Fine-Tuned model is usually faster at answering because it already "knows" the answer and doesn't have to spend time searching through a database first. However, RAG is often cheaper to maintain in the long run because you don't need to pay for constant retraining. The trade-off is that RAG requires sending a lot of extra text (the retrieved documents) to the AI for every single question, which can make the "per-message" cost higher compared to a concise Fine-Tuned model.

### Hybrid Approaches

Because both methods have strengths, the cutting-edge approach in 2025 is to use both together. One popular method is RAFT (Retrieval Augmented Fine Tuning). In this approach, you Fine-Tune the model not to memorize facts, but to memorize how to use RAG better. You teach the model: "When you see a document that looks like X, extract the answer like Y." This creates a "smart librarian" model that is an expert at reading your specific type of documents, even though the documents themselves live in a dynamic RAG database. This gives you the reliability of Fine-Tuning with the freshness of RAG.
