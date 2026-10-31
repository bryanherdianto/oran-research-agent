# O-RAN Architecture Relevance

> [!NOTE]
> **STATUS**: `COMPLETED`  
> **DEADLINE**: `2026/01/16 17.00`

## References

- [O-RAN Alliance: O-RAN Architecture Description](https://specifications.o-ran.org/specifications)
- [A Survey on Open Radio Access Networks: Challenges, Research Directions, and Open Source Approaches](https://www.mdpi.com/1424-8220/24/3/1038)
- [Voyager: An Open-Ended Embodied Agent with Large Language Models](https://arxiv.org/abs/2305.16291)

## Table of Contents

- [Motivation for Disaggregated Architecture](#motivation-for-disaggregated-architecture)
  - [The Monolith Problem (Telecom vs AI)](#the-monolith-problem-telecom-vs-ai)
  - [Vendor Lock-in and Rigidity](#vendor-lock-in-and-rigidity)
  - [Need for Modular Scalability](#need-for-modular-scalability)
  - [Disaggregation as a Solution](#disaggregation-as-a-solution)
- [What is O-RAN Architecture](#what-is-o-ran-architecture)
  - [Definition and Scope](#definition-and-scope)
  - [Why O-RAN Exists](#why-o-ran-exists)
  - [High-Level Architecture](#high-level-architecture)
  - [The AI Agent Analogy](#the-ai-agent-analogy)
- [Core Architectural Components](#core-architectural-components)
  - [The Control Plane (RICs)](#the-control-plane-rics)
  - [The User Plane (Data Flow)](#the-user-plane-data-flow)
  - [Open Interfaces (A1, E2, O1)](#open-interfaces-a1-e2-o1)
  - [Intelligent Controllers (xApps)](#intelligent-controllers-xapps)
- [Mapping O-RAN to AI Agents](#mapping-o-ran-to-ai-agents)
  - [Non-RT RIC: The Planner AI](#non-rt-ric-the-planner-ai)
  - [Near-RT RIC: The Helper AI](#near-rt-ric-the-helper-ai)
  - [xApps: Special Tools](#xapps-special-tools)
  - [E2 Interface: The Language (MCP)](#e2-interface-the-language-mcp)
- [Key Principles Applied](#key-principles-applied)
  - [CUPS (Control/User Plane Separation)](#cups-controluser-plane-separation)
  - [Vendor Agnostic Modularity](#vendor-agnostic-modularity)
  - [Closed-Loop Control](#closed-loop-control)
  - [Standardized Interoperability](#standardized-interoperability)
- [System Boundaries and Stability](#system-boundaries-and-stability)
  - [Latency Budgets in Reasoning](#latency-budgets-in-reasoning)
  - [Interface Contracts](#interface-contracts)
  - [Failure Handling and Fallback](#failure-handling-and-fallback)
- [O-RAN vs Monolithic Agents](#o-ran-vs-monolithic-agents)
  - [Architectural Differences](#architectural-differences)
  - [Flexibility vs Complexity](#flexibility-vs-complexity)
  - [The "Ecosystem" Benefit](#the-ecosystem-benefit)
- [O-RAN in Literature Research Workflows](#o-ran-in-literature-research-workflows)
  - [Strategic Planning (Non-RT RIC)](#strategic-planning-non-rt-ric)
  - [Execution & Sensing (xApps)](#execution--sensing-xapps)
  - [Data Ingestion (User Plane)](#data-ingestion-user-plane)
  - [Reporting (Actuation)](#reporting-actuation)
- [Design Constraints](#design-constraints)
  - [Integration Overhead](#integration-overhead)
  - [Context Synchronization](#context-synchronization)
  - [Tool Availability](#tool-availability)

## Motivation for Disaggregated Architecture

### The Monolith Problem (Telecom vs. AI)

![Monolith vs Disaggregated Architecture](/assets/comparison-disaggregated.jpg)

Traditionally, both phone networks and AI systems were built as "Black Boxes," which are systems where all the logic is hidden inside a single, inseparable unit.

- **Telecom:** Hardware and software were tightly coupled. If you bought an antenna from one company (like Ericsson or Nokia), you were forced to use their software and controllers too.
- **AI:** Most AI systems are built as a single, long script where the thinking logic, the tools, and the data are all mixed together. This makes the code very brittle and hard to update.

This "all-in-one" design is known as a **Monolith**. It's easy to build at first, but it makes it impossible to swap parts or scale the system as it gets more complex.

### Vendor Lock-in and Rigidity

- **Telecom:** Historically, phone companies couldn't use a specialized antenna from Company A with a high-speed controller from Company B. They were "locked in" to one vendor's ecosystem.

- **AI:** Similarly, many AI developers write code that only works with one specific provider (like OpenAI). If a better or cheaper model (like Claude or Llama) is released, they often have to rewrite their entire application. O-RAN principles solve this by creating "open interfaces" that allow you to swap AI models as easily as changing a lightbulb.

### Need for Modular Scalability

As the job of doing research gets bigger, one simple computer program cannot do everything (like planning, searching, reading, and writing). We need to separate the "Thinking" part from the "Storage" part so we can make each one stronger when needed.

### Disaggregation as a Solution

Breaking the system into smaller parts makes it easier to improve each piece. For example, we can use a cheap AI for simple tasks like searching and a smart AI for hard tasks like thinking.

## What is O-RAN Architecture

### Definition and Scope

O-RAN (Open Radio Access Network) is a set of rules for building phone networks. It breaks the network into parts that can talk to each other easily using common languages.

### Why O-RAN Exists

It was made so companies are not forced to use just one vendor. It makes the network more flexible by using software to control different parts.

### High-Level Architecture

In the O-RAN world, the network is split into a hierarchy of "smart layers":

1. **Service Management and Orchestration (SMO):** The "Big Boss" that sets the high-level goals (e.g., "Provide 5G coverage to this city").
2. **Non-Real-Time RIC:** The "Strategic Brain" that performs long-term planning and optimization (decisions taking 1 second or more).
3. **Near-Real-Time RIC:** The "Tactical Helper" that makes fast, split-second decisions (decisions taking less than 1 second).
4. **O-CU / O-DU / O-RU:** The "Physical Body" (antennas and processors) that actually sends and receives data.

### The AI Agent Analogy

![Three types of RICs](/assets/types-ric.jpg)

We apply this exact same "smart hierarchy" to our Literature Review Agent:

- **SMO:** The **Human User** (you provide the research topic and the deadline).
- **Non-RT RIC:** The **Planner Agent** (a high-reasoning model like GPT-4o that decides _how_ to approach the research).
- **Near-RT RIC:** The **Executor Agent** (a faster model like GPT-4o-mini that manages the specific tools and follows the plan).
- **CU/DU/RU:** The **Technical Tools** (the scrapers, PDF parsers, and databases that actually handle the data).

## Core Architectural Components

### The Control Plane (RICs)

This is the "Brain" of the operation. It handles the thinking and logic but does not handle the big files directly.

- _In this project:_ The LLM inference process.

### The User Plane (Data Flow)

This is the "Data Highway" where actual information (like large files and raw text) travels.

- _In this project:_ This includes the raw PDF files from ArXiv/3GPP and the entries in our Vector Database. By keeping this separate, the "Brain" doesn't have to memorize every word of a 100-page paper; it just knows where to find the data when it's needed.

### Open Interfaces (A1, E2, O1)

![3GPP and O-RAN Architecture](/assets/3gpp-oran-architecture.jpg)

In O-RAN, different parts talk to each other through "Open Interfaces." Think of these as universal translator cables (like USB-C) that work regardless of who built the device.

- **A1:** Used for sending "intent" or general advice from the Big Brain to the Helper.
- **E2:** Used for direct control and collecting real-time "telemetry" (feedback) on what the tools are doing.

### Intelligent Controllers (xApps)

xApps are specialized "micro-apps" that run on the Near-RT RIC. They are like skills or apps on a smartphone. Each xApp focuses on one specific problem. For example, one xApp might optimize signal power, while in our project, a "Citation xApp" might focus purely on verifying that a paper's references are real.

## Mapping O-RAN to AI Agents

### Non-RT RIC: The Planner AI

- **Role:** Thinking about the long-term goal and making a plan.

- **Model:** Smart but slower AI models (like GPT-4).
- **Task:** "Make a plan to research the last 5 years of new AI methods."

### Near-RT RIC: The Helper AI

- **Role:** Quickly following the plan and using tools.

- **Model:** Fast and cheap AI models (like GPT-4o-mini).
- **Task:** "The plan says search ArXiv, so I will do that now."

### xApps: Special Tools

- **Role:** Specific jobs that the AI can use to finish the task.

- **Examples:** `ArXiv_Fetcher`, `PDF_Parser`, and `Paper_Writer`.

### E2 Interface: The Language (MCP)

- **Role:** The common language that lets the Helper AI talk to all the tools easily without needing special code for each one.

## Key Principles Applied

### CUPS (Control/User Plane Separation)

This is a core principle where we keep the "Thinking" (Control Plane) completely separate from the "Data" (User Plane).

- _The Benefit:_ Imagine if you had to memorize a whole library before you could answer a question. That's a Monolith. With **CUPS**, the AI acts as a researcher who knows _how_ to use the library but doesn't have to carry the books in its head. This saves memory and allows the AI to stay fast even when the amount of data grows to thousands of papers.

### Vendor Agnostic Modularity

The system is built so we can swap out the "Brain" (the AI) for a better one without breaking the "Body" or the tools it uses.

### Closed-Loop Control

A standard AI agent often follows a "One-Shot" path: It searches, it writes, it finishes. If the search results were bad, the final paper is bad. In O-RAN, we use a **Closed-Loop** where the system constantly checks its own work:

1. **Sense:** Read the first few lines of a retrieved paper.
2. **Analyze:** "Is this actually about 6G Beamforming or just general 5G?"
3. **Plan:** If it's the wrong topic, update the search keywords.
4. **Execute:** Search again with the better keywords.

### Standardized Interoperability

Using a standard language (like MCP) makes sure all tools look the same to the AI. This keeps things organized and prevents confusion.

## System Boundaries and Stability

### Latency Budgets in Reasoning

Just like a phone network has speed limits, our AI has limits on how much it can remember and how much it costs to use. The Planner AI must make a plan that fits inside these limits.

### Interface Contracts

The common language (MCP) has strict rules. If a tool gives back an answer that looks weird, the system can handle it without crashing the whole AI.

### Failure Handling and Fallback

If the Helper AI cannot find any papers, it tells the Planner AI. The Planner then comes up with a new idea. This is like a feedback loop.

## O-RAN vs Monolithic Agents

### Architectural Differences

| Feature        | Monolithic Agent    | O-RAN Inspired Agent   |
| :------------- | :------------------ | :--------------------- |
| **Structure**  | Single Script       | Disaggregated Services |
| **Tools**      | Hardcoded Functions | Modular xApps          |
| **Logic**      | Linear Execution    | Closed-Loop Control    |
| **Interfaces** | Proprietary         | Standardized (MCP)     |

### Flexibility vs Complexity

- **Monolith:** Easier to start with, but very hard to fix or grow when it gets bigger.

- **O-RAN:** Harder to set up at first, but easy to grow and change later.

### The "Ecosystem" Benefit

By using a standard language, we can use tools made by other people (like a "Google Drive Tool") without having to rewrite our own code.

## O-RAN in Literature Research Workflows

### Strategic Planning (Non-RT RIC)

The AI looks at the main topic and breaks it down into smaller questions.

### Execution & Sensing (xApps)

- **Journal Tool:** Connects to websites like ArXiv to find papers.

- **Citation Tool:** Finds the list of other papers mentioned in a PDF.

### Data Ingestion (User Plane)

Downloaded papers are sent to a special database. This keeps the AI's mind clear so it does not get overwhelmed by too much information at once.

### Reporting (Actuation)

The Writing Tool takes the final summary and references and puts them into a document for you to read.

## Design Constraints

### Integration Overhead

Setting this up is harder because you have to manage many parts (like databases and servers) instead of just one simple script.

### Context Synchronization

Making sure the Planner AI knows exactly what the Helper AI has done requires keeping very good notes.

### Tool Availability

The system only works if the tools we need already exist. If a tool for a specific website isn't available, we have to build it ourselves.
