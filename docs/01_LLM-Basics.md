# LLM Basics

> [!NOTE]
> **STATUS**: `COMPLETED`  
> **DEADLINE**: `2026/01/13 14.00`

## References

- [A Beginner's Guide to Large Language Models](https://www.freecodecamp.org/news/a-beginners-guide-to-large-language-models/)
- [Large Language Model (LLM)](https://www.geeksforgeeks.org/artificial-intelligence/large-language-model-llm/)
- [Eliza: The First Step in Human-Computer Interaction through Natural Language Processing](https://www.geeksforgeeks.org/artificial-intelligence/eliza-the-first-step-in-human-computer-interaction-through-natural-language-processing/)
- [Advanced LLM Terminology and Glossary](https://mtugrull.medium.com/advanced-llm-terminology-glossary-327a8982f606)
- [Training language models to follow instructions with human feedback](https://arxiv.org/abs/2203.02155)
- [Survey of Hallucination in Natural Language Generation](https://arxiv.org/abs/2202.03629)
- [Large Language Models are Zero-Shot Reasoners](https://arxiv.org/abs/2205.11916)
- [QLoRA: Efficient Finetuning of Quantized LLMs](https://arxiv.org/abs/2305.14314)

## Table of Contents

- [Introduction and Evolution of LLMs](#introduction-and-evolution-of-llms)
- [Working Mechanism](#working-mechanism)
- [How to Train an LLM](#how-to-train-an-llm)
- [Popular LLMs](#popular-llms)
- [Applications of LLMs](#applications-of-llms)
- [Challenges and Limitations](#challenges-and-limitations)
- [Key Terminology](#key-terminology)
- [Applications to Run LLMs](#applications-to-run-llms)
- [RLHF (Reinforcement Learning from Human Feedback)](#rlhf-reinforcement-learning-from-human-feedback)
- [Solving Hallucination](#solving-hallucination)
- [Prompt Engineering Techniques](#prompt-engineering-techniques)
- [Quantization](#quantization)

## Introduction and Evolution of LLMs

Large Language Models (LLMs) are AI systems designed to understand and create text that sounds like it was written by a person. Think of an LLM as a computer program that has read trillions of sentences. This training helps it understand complex ideas and explain them clearly. The very first model of this kind was ELIZA, created in 1966 by Joseph Weizenbaum. ELIZA held simple conversations by matching patterns in text. Today, famous LLMs include OpenAI's GPT-4, Google's Gemini, Meta's Llama, and Anthropic's Claude.

## Working Mechanism

LLMs use a design called the transformer architecture. This design allows the model to look at all the words in a sentence at once, rather than one by one. This helps the model understand the context and how words relate to each other, even if they are far apart. Because this architecture can process many things at the same time, it is much faster and smarter than older AI systems. After looking at the input, the model predicts the best words to follow, creating a natural-sounding response.

![Working Mechanism LLM](/assets/working-mechanism-llm.jpg)

First, your text is turned into numbers that the computer can understand. This step is called **input embeddings**. Next, **positional encoding** is added to tell the model the order of the words. Then, the **self-attention mechanism** helps the model figure out how words in a sentence relate to each other. To be more thorough, the model uses **multi-head attention**, which means it looks at these relationships from many different angles at once. After that, **feed-forward layers** help the model spot deeper patterns. Finally, **decoding** creates the response one word at a time.

## How to Train an LLM

Below is the process of training an LLM:

1. **Data Collection**  
    The first step to training an LLM is to collect a large amount of data. This data can come from a variety of sources, including books, websites, research papers, and social media. The goal is to have a diverse and representative dataset that can help the model learn a wide range of patterns and relationships in the data.

2. **Learning Patterns**
    The second step is to let the model learn patterns from the data. This is done by training the model on the data, which allows it to identify and learn patterns in the text. These patterns include grammar rules, word associations, contextual relationships, and even some level of common sense. By processing this data, the model begins to understand how language works.

3. **Fine-Tuning**
    After the initial training, the model is fine-tuned for specific tasks. This involves adjusting the model's parameters to optimize its performance for tasks such as translation, summarization, sentiment analysis, or question-answering.

4. **Evaluation and Testing**
    Once the model is trained, it is rigorously tested against a series of benchmarks to evaluate its accuracy, efficiency, and reliability. This step ensures that the model performs well in real-world applications.

## Popular LLMs

Some of the most widely used LLMs include:

- **OpenAI o1, o3, and GPT-4o**: The "o" series leads in complex reasoning and STEM tasks, while GPT-4o remains the standard for fast, multimodal dialogue.
- **Gemini 3.0 (Google DeepMind)**: The successor to 1.5, featuring native multimodal capabilities, faster response times, and "agentic" abilities to perform actions on your behalf.
- **Claude 3.5 and Claude 4 (Anthropic)**: Known for "Sonnet" and "Opus" tiers; currently, the gold standard for coding, nuance, and reliable reasoning with a focus on safety.
- **Llama 4 (Meta)**: The reigning king of open-weight models, offering GPT-4 class performance on local hardware; widely used for custom enterprise applications.
- **DeepSeek V3 and R1**: A massive disruptor in the open space, offering top-tier reasoning and coding performance (rivaling OpenAI) at a fraction of the cost.
- **Mistral Large 2 and Pixtral**: Highly efficient European models; "Pixtral" adds vision capabilities to their famous sparse mixture-of-experts architecture.
- **Qwen 3 (Alibaba)**: A dominant open-weight model excelling in mathematics and coding benchmarks, often outperforming larger Western models.
- **Foundational Architectures (BERT, RoBERTa, T5)**: While no longer used for "chat," these remain the backbone of industry NLP for tasks like search ranking, sentiment analysis, and embeddings.

## Applications of LLMs

- **Game Development**: LLMs are used to create more dynamic and responsive characters in video games. These AI-driven characters can engage with players more realistically and interactively.
- **Music and Art Generation**: AI models are now capable of composing music, generating artwork, and even writing scripts for movies, pushing the boundaries of creative expression.
- **Literature Review**: LLMs can sift through vast amounts of research papers to provide concise summaries, identify trends, and suggest new research directions.
- **Educational Tools**: AI-powered tutors can offer personalized learning experiences by adapting to a student's progress and needs. These tools can provide instant feedback and tailored study plans.
- **Medical Record Summarization**: LLMs can assist healthcare professionals by summarizing patient records, making it easier to review critical information and make informed decisions.
- **Diagnostic Assistance**: AI models can analyze patient data and medical literature to assist doctors in diagnosing diseases and recommending treatments.
- **Chatbots**: Many companies deploy AI-powered chatbots that can understand and respond to customer inquiries in real time. These chatbots can handle a wide range of tasks, from answering frequently asked questions to processing orders.
- **Personal Assistants**: Virtual assistants like Siri and Alexa use LLMs to interpret and respond to voice commands, providing users with information, reminders, and entertainment on demand.
- **Writing Assistance**: Tools like Grammarly utilize LLMs to provide real-time suggestions for improving grammar, style, and clarity in writing. Whether you're drafting an email or writing a novel, LLMs can help you polish your text.
- **Automated Storytelling**: AI models can now generate creative content, from short stories to full-length novels. These models can emulate the style of famous authors or even create entirely new literary styles.

## Challenges and Limitations

While powerful, LLMs are not perfect. Understanding their limitations is crucial for effective use:

- **Hallucinations**: LLMs can confidently generate false or misleading information. They predict the next probable word, not necessarily the factual truth.
- **Bias and Fairness**: Since models are trained on internet data, they can inherit and amplify societal biases regarding race, gender, and culture.
- **Context Window Limits**: Every model has a limit on how much text it can remember in a single conversation (context window). Once exceeded, the model will forget earlier parts of the chat.
- **Resource Intensity**: Training and running these models requires massive computational power (GPUs) and energy, raising concerns about carbon footprints and high operational costs.
- **Privacy**: There are ongoing concerns about models training on sensitive or copyrighted data without consent.

## Key Terminology

- **Token**: The basic unit of text for an LLM. It can be a word, part of a word, or a character. As a rule of thumb, 1,000 tokens are about 750 words.
- **Parameters**: The internal settings (weights) learned by the model during training. Generally, higher parameter counts (like 70B or 8B) correlate with higher intelligence.
- **Temperature**: A setting that controls the creativity of the output. Low temperature (like 0.2) makes the model focused and predictable, while high temperature (like 0.8) makes it more random and creative.
- **Context Window**: The maximum amount of text (tokens) the model can consider at one time.
- **Hallucination**: When an LLM generates a response that sounds plausible but is factually incorrect or nonsensical.
- **Multimodal Model**: An AI processing multiple data types (like text or images), like GPT-4. By integrating different types of data (like text and images), it can do things like describe an image or create one from text.
- **Gradient Descent**: A core optimization method minimizing a model's loss function by iteratively updating parameters in the negative gradient direction.

## Applications to Run LLMs

Here are some applications to run LLMs:

1. **Local Runners**: These applications run on your own computer, but they depend on your hardware resources, like CPU, GPU, and RAM.
    - **Ollama**: A popular tool that lets developers download and run models like Llama 3 or Mistral easily.
    - **LM Studio**: A fantastic desktop application with a graphical interface (GUI). It's great for testing models without writing code.

2. **Cloud/Inference APIs**: These are paid services where you rent computing power.
    - **HuggingFace**: Often called the "GitHub of AI," this platform lets you explore and run thousands of models from their massive library.
    - **Groq**: Famous for insane speed. They use custom hardware (LPU or Language Processing Unit) to make LLMs respond instantly.
    - **OpenRouter**: A unified API that lets you switch between OpenAI, Anthropic, Google, and Llama models with a single line of code.

## RLHF (Reinforcement Learning from Human Feedback)

When a model is first pre-trained, it only knows how to predict the next word. For example, if you ask a raw model, "How do I bake a cake?" it might answer, "and then you eat it. Ingredients: Flour, sugar" or it might just ask another question like "How do I boil an egg?" This happens because it is just trying to complete a pattern it saw on the internet.

RLHF is the training phase that teaches the model to stop just predicting and start being helpful. RLHF is the technique for teaching the model how to follow instructions. It ensures the model's behavior aligns with human intent.

![RLHF Process](/assets/rlhf-process.png)

The 3-step process involved with RLHF is:

- **Supervised Fine-Tuning (SFT)**: Humans write prompt-response pairs. The model is trained on this high-quality data to learn the general format of "answering a question."
- **Reward Modeling (RM)**: The model generates multiple responses to a prompt. Human rankers vote on which response is better. A "Reward Model" is trained to predict these human preferences.
- **Reinforcement Learning (PPO)**: The SFT model acts as a policy. It generates text, the Reward Model assigns a score, and the model updates its weights (using Proximal Policy Optimization) to maximize that score.

## Solving Hallucination

![Visual Question Hallucination](/assets/visual-question-hallucination.png)

A "hallucination" is when an AI gives a wrong answer but sounds very confident about it. This happens because LLMs are designed to predict the next word based on patterns, not to look up facts in a real-time database.

**Key Ways to Fix This:**

- **RAG (Retrieval-Augmented Generation)**: Instead of the AI guessing from memory, it first looks up information in a trusted set of documents (like a digital library) and then summarizes the answer for you.
- **Grounding**: This means forcing the AI to only use the information given to it and asking it to cite exactly where it found the answer.
- **Sampling Parameters**: By lowering the "temperature" setting (for example, to 0.0 or 0.2), you make the model more robotic and focused on facts rather than being creative or random.
- **DoLa (Decoding by Contrasting Layers)**: A technical method where the AI double-checks itself by comparing different layers of its "brain" to see if a fact is real or just a likely-sounding sentence.

## Prompt Engineering Techniques

Prompt engineering is just a fancy way of saying "writing better instructions." By changing how you ask a question, you can get much better results without needing to change the AI itself.

![Prompting Techniques](/assets/prompting-techniques.png)

**Common Techniques:**

- **Zero-Shot**: Asking the AI to do something without giving it any examples.
  - *Example:* "Translate this sentence to Spanish: [Text]"
- **Few-Shot**: Giving the AI a few examples so it understands the pattern you want.
  - *Example:* "I love this! -> Positive, This is boring -> Negative, I am excited! -> [AI completes with Positive]"
- **Chain of Thought (CoT)**: Asking the AI to "think step-by-step." This helps it slow down and solve tricky math or logic problems by showing its reasoning at each stage.
  - *Example:* "Roger has 5 tennis balls. He buys 2 more cans of tennis balls. Each can has 3 balls. How many balls does he have now? Think step-by-step."
- **System Prompts**: Giving the AI a specific role to play, like "You are a senior computer programmer" or "You are a helpful travel agent." This helps it use the right tone and technical words.
  - *Example:* "You are a friendly Yoda-style guide. Explain how to make tea."

## Quantization

Quantization is the process of shrinking an AI model so it runs faster and uses less memory. It's like saving a high-definition photo as a smaller JPEG (it still looks great, but it takes up much less space).

**How it Works:**
Normally, models store information in very detailed numbers. Quantization rounds these numbers down to simpler versions. This makes the file size much smaller without losing too much "intelligence."

**Benefits:**

- **Saves Memory**: A large model that usually needs a very expensive computer might now fit on a standard laptop.
- **Faster Speed**: Because the numbers are simpler, the computer can do the math faster, giving you quicker responses.

**Techniques:**

- **Post-Training Quantization (PTQ)**: Shrinking the model after it has already finished its training.
- **QLoRA**: A smart way to shrink the main model while still being able to teach it new things on regular consumer hardware.
