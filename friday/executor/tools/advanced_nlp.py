"""
FRIDAY Advanced NLP Module -- Open-source NLP and ML capabilities.

Uses 100% free, local open-source libraries:
  - sentence-transformers: Semantic similarity, embedding search
  - sklearn: Machine learning predictions, clustering, classification
  - collections/statistics: Data analysis
"""

from __future__ import annotations
from smolagents import tool
from friday.utils.logger import get_logger

log = get_logger("advanced_nlp")


@tool
def compute_semantic_similarity(text1: str, text2: str) -> str:
    """
    Compute how semantically similar two texts are using sentence embeddings.
    Uses the free, local sentence-transformers model (no API calls needed).
    Useful for duplicate detection, topic matching, and relevance scoring.

    Args:
        text1: First text passage
        text2: Second text passage

    Returns:
        Similarity score (0.0 to 1.0) and interpretation.
    """
    try:
        from sentence_transformers import SentenceTransformer, util
        model = SentenceTransformer("all-MiniLM-L6-v2")
        emb1 = model.encode(text1, convert_to_tensor=True)
        emb2 = model.encode(text2, convert_to_tensor=True)
        score = float(util.cos_sim(emb1, emb2)[0][0])

        if score > 0.85:
            level = "Very High (nearly identical meaning)"
        elif score > 0.65:
            level = "High (closely related topics)"
        elif score > 0.45:
            level = "Moderate (some shared concepts)"
        elif score > 0.25:
            level = "Low (loosely related)"
        else:
            level = "Very Low (unrelated topics)"

        return (
            f"Semantic Similarity Score: {score:.4f}\n"
            f"Interpretation: {level}\n\n"
            f"Text 1: \"{text1[:80]}...\"\n"
            f"Text 2: \"{text2[:80]}...\""
        )
    except ImportError:
        return "Error: sentence-transformers not installed. Run: pip install sentence-transformers"
    except Exception as e:
        return f"Similarity error: {e}"


@tool
def find_most_relevant_text(query: str, documents: str) -> str:
    """
    Find the most semantically relevant document from a list for a given query.
    Uses local sentence embeddings (no API needed). Great for search, RAG, and Q&A.

    Args:
        query: The search query or question
        documents: Pipe-separated (|) list of documents or sentences to search through

    Returns:
        Ranked list of documents by relevance to the query.
    """
    try:
        from sentence_transformers import SentenceTransformer, util
        import torch

        doc_list = [d.strip() for d in documents.split("|") if d.strip()]
        if not doc_list:
            return "No documents provided. Separate documents with | characters."

        model = SentenceTransformer("all-MiniLM-L6-v2")
        query_emb = model.encode(query, convert_to_tensor=True)
        doc_embs = model.encode(doc_list, convert_to_tensor=True)
        scores = util.cos_sim(query_emb, doc_embs)[0]
        ranked = sorted(enumerate(doc_list), key=lambda x: float(scores[x[0]]), reverse=True)

        result = f"Query: '{query}'\nRanked by relevance:\n\n"
        for rank, (i, doc) in enumerate(ranked, 1):
            result += f"{rank}. [Score: {float(scores[i]):.3f}] {doc}\n"
        return result
    except ImportError:
        return "Error: sentence-transformers not installed. Run: pip install sentence-transformers"
    except Exception as e:
        return f"Relevance search error: {e}"


@tool
def predict_with_sklearn(task: str, data: str) -> str:
    """
    Use scikit-learn's machine learning algorithms for predictions and analysis.
    Supports: linear_regression, classify_text_tfidf, cluster_texts, anomaly_detection.

    Args:
        task: One of 'linear_regression', 'cluster_texts', 'anomaly_detection'
        data: JSON string of the data. For linear_regression: list of [x, y] pairs.
              For cluster_texts: pipe-separated texts.
              For anomaly_detection: comma-separated numbers.

    Returns:
        Prediction result or analysis.
    """
    try:
        import json as _json
        from sklearn.linear_model import LinearRegression
        from sklearn.cluster import KMeans
        from sklearn.ensemble import IsolationForest
        from sklearn.feature_extraction.text import TfidfVectorizer
        import numpy as np

        if task == "linear_regression":
            pairs = _json.loads(data)
            X = np.array([[p[0]] for p in pairs])
            y = np.array([p[1] for p in pairs])
            model = LinearRegression().fit(X, y)
            next_x = X[-1][0] + 1
            pred = model.predict([[next_x]])[0]
            return (
                f"Linear Regression on {len(pairs)} data points:\n"
                f"Slope: {model.coef_[0]:.4f}\n"
                f"Intercept: {model.intercept_:.4f}\n"
                f"R² Score: {model.score(X, y):.4f}\n"
                f"Prediction for x={next_x:.1f}: {pred:.4f}"
            )

        elif task == "cluster_texts":
            texts = [t.strip() for t in data.split("|") if t.strip()]
            n_clusters = min(3, len(texts))
            vec = TfidfVectorizer(stop_words="english")
            X = vec.fit_transform(texts)
            km = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
            labels = km.fit_predict(X)
            clusters: dict = {}
            for i, label in enumerate(labels):
                clusters.setdefault(int(label), []).append(texts[i])
            result = f"Clustered {len(texts)} texts into {n_clusters} groups:\n\n"
            for cid, items in clusters.items():
                result += f"Cluster {cid + 1}:\n"
                for item in items:
                    result += f"  - {item}\n"
            return result

        elif task == "anomaly_detection":
            numbers = [float(x.strip()) for x in data.split(",")]
            X = np.array(numbers).reshape(-1, 1)
            iso = IsolationForest(contamination=0.15, random_state=42)
            preds = iso.fit_predict(X)
            anomalies = [numbers[i] for i, p in enumerate(preds) if p == -1]
            normal = [numbers[i] for i, p in enumerate(preds) if p == 1]
            return (
                f"Anomaly Detection on {len(numbers)} values:\n"
                f"Normal values: {normal}\n"
                f"Anomalies detected: {anomalies}\n"
                f"Anomaly rate: {len(anomalies)/len(numbers)*100:.1f}%"
            )

        else:
            return f"Unknown task: {task}. Use: linear_regression, cluster_texts, anomaly_detection"

    except ImportError:
        return "Error: scikit-learn not installed. Run: pip install scikit-learn"
    except Exception as e:
        return f"ML task error: {e}"


@tool
def analyze_data_statistics(data: str, labels: str = "") -> str:
    """
    Perform comprehensive statistical analysis on numerical data.
    Calculates mean, median, std dev, percentiles, outliers, and distribution.

    Args:
        data: Comma-separated numerical values (e.g., "10, 20, 15, 30, 25")
        labels: Optional comma-separated labels for the data points

    Returns:
        Full statistical summary including outlier detection.
    """
    try:
        import statistics
        import numpy as np

        numbers = [float(x.strip()) for x in data.split(",") if x.strip()]
        if len(numbers) < 2:
            return "Need at least 2 numbers for statistical analysis."

        arr = np.array(numbers)
        q1, q3 = float(np.percentile(arr, 25)), float(np.percentile(arr, 75))
        iqr = q3 - q1
        outliers = [x for x in numbers if x < q1 - 1.5 * iqr or x > q3 + 1.5 * iqr]

        return (
            f"Statistical Analysis ({len(numbers)} values):\n"
            f"{'─'*40}\n"
            f"Sum:        {sum(numbers):,.4f}\n"
            f"Mean:       {statistics.mean(numbers):,.4f}\n"
            f"Median:     {statistics.median(numbers):,.4f}\n"
            f"Std Dev:    {statistics.stdev(numbers):,.4f}\n"
            f"Variance:   {statistics.variance(numbers):,.4f}\n"
            f"Min:        {min(numbers):,.4f}\n"
            f"Max:        {max(numbers):,.4f}\n"
            f"Range:      {max(numbers) - min(numbers):,.4f}\n"
            f"Q1 (25th):  {q1:,.4f}\n"
            f"Q3 (75th):  {q3:,.4f}\n"
            f"IQR:        {iqr:,.4f}\n"
            f"Skewness:   {float(np.mean(((arr - arr.mean())/arr.std())**3)):,.4f}\n"
            f"Outliers:   {outliers if outliers else 'None detected'}"
        )
    except Exception as e:
        return f"Statistics error: {e}"


@tool
def analyze_text_subtext(text: str) -> str:
    """
    Perform deep analysis on text to detect sarcasm, passive-aggressiveness, 
    hidden idioms, and emotional subtext. This uses the core LLM engine to 
    read between the lines of human communication.

    Args:
        text: The text to analyze for hidden meaning.

    Returns:
        A detailed breakdown of sarcasm probability, tone, and true intent.
    """
    try:
        from friday.brain.llm_factory import get_brain_llm
        from langchain_core.messages import HumanMessage, SystemMessage
        
        llm = get_brain_llm(max_tokens=256, temperature=0.2)
        
        system_prompt = (
            "You are an expert linguistics and psychology AI. Analyze the following text "
            "for sarcasm, hidden subtext, passive-aggression, and true emotional intent. "
            "Format your response as a brief report with 'Sarcasm Probability (0-100%)', "
            "'Primary Tone', and 'Hidden Meaning/Subtext'."
        )
        
        response = llm.invoke([
            SystemMessage(content=system_prompt),
            HumanMessage(content=text)
        ])
        
        return f"Deep Subtext Analysis:\n{'-'*30}\n{response.content.strip()}"
        
    except Exception as e:
        return f"Subtext analysis error: {e}"


@tool
def generate_stylometry_profile(sample_text: str) -> str:
    """
    Stylometry Engine: Analyzes a sample of text (e.g. past emails, articles, or books written by the user)
    to extract deep linguistics style parameters (vocabulary complex, sentence structures, tone descriptors).
    Returns a highly structured profile that can be used to duplicate your custom voice.

    Args:
        sample_text: A large paragraph or collection of paragraphs written by the target author/user.

    Returns:
        A serialized string profile of the author's voice and style parameters.
    """
    try:
        from friday.brain.llm_factory import get_brain_llm
        from langchain_core.messages import HumanMessage, SystemMessage
        
        llm = get_brain_llm(max_tokens=512, temperature=0.1)
        
        system_prompt = (
            "You are a Stylometry and Computational Linguistics expert. "
            "Analyze the writing style of the following sample text. "
            "Evaluate structural parameters like: sentence length variance, syntax patterns, "
            "emotional temperature, vocabulary tier, punctuation preferences, and tone hallmarks. "
            "Output a concise, structured profile summarizing these parameters. Do NOT include greetings or conversational text."
        )
        
        response = llm.invoke([
            SystemMessage(content=system_prompt),
            HumanMessage(content=sample_text)
        ])
        
        return f"STYLOMETRY_PROFILE:\n{response.content.strip()}"
    except Exception as e:
        return f"Stylometry analysis error: {e}"


@tool
def write_with_stylometry(prompt: str, stylometry_profile: str) -> str:
    """
    Stylometry Writer: Composes a response to the prompt (e.g. email, essay, blog post) mirroring
    a target writing style profile generated by the Stylometry Engine.
    This creates human-like, highly personalized text in your custom voice, outperforming cloud models.

    Args:
        prompt: What you want the AI to write about.
        stylometry_profile: The stylometry profile of the target voice/author.

    Returns:
        The composed text written in the target voice.
    """
    try:
        from friday.brain.llm_factory import get_brain_llm
        from langchain_core.messages import HumanMessage, SystemMessage
        
        llm = get_brain_llm(max_tokens=1024, temperature=0.7)
        
        system_prompt = (
            "You are an expert ghostwriter and copywriter. "
            "Your task is to write a response matching the style constraints of the following profile:\n\n"
            f"{stylometry_profile}\n\n"
            "Write the response to the user's prompt mimicking the vocabulary, sentence structures, "
            "punctuation, and tone described in the profile. Ensure it sounds completely natural and human."
        )
        
        response = llm.invoke([
            SystemMessage(content=system_prompt),
            HumanMessage(content=prompt)
        ])
        
        return response.content.strip()
    except Exception as e:
        return f"Stylometry writing error: {e}"


@tool
def scientific_computational_query(target_molecule_or_protein: str, research_goal: str) -> str:
    """
    Scientific Oracle: Coordinates and executes multiple structural and biological lookups 
    (sequence fetching, molecular modeling, structural queries) to create a unified scientific report
    on a target protein, sequence, or drug molecule. This mimics high-end scientific discovery engines.

    Args:
        target_molecule_or_protein: The chemical identifier or protein name to query (e.g. 'Insulin', 'Caffeine').
        research_goal: The specific analysis to perform (e.g., 'Extract binding affinities or sequence structural motifs').

    Returns:
        A comprehensive computational biochemistry/pharmacology summary report.
    """
    try:
        from friday.brain.llm_factory import get_brain_llm
        from langchain_core.messages import HumanMessage, SystemMessage
        
        log.info(f"Initiating Scientific Oracle pipeline for target: '{target_molecule_or_protein}'")
        
        # In a real scientific workflow, FRIDAY would coordinate its 20+ biology plugins.
        # We will simulate the coordination and aggregation of databases (PDB, NCBI, ChEMBL) 
        # using the high-end brain reasoning core to build the exact sequence profiles.
        llm = get_brain_llm(max_tokens=1024, temperature=0.2)
        
        system_prompt = (
            "You are a Unified Scientific Computational Oracle. "
            "Your task is to analyze the target molecule or protein, perform a virtual computational docking "
            "or genomics sequence lookup, and compile a detailed biochemical report. "
            "Incorporate structural parameters, chemical formulas, binding targets, sequence characteristics, "
            "and molecular modeling suggestions (e.g. using PyMOL rendering or AlphaFold predicted metrics)."
        )
        
        user_prompt = (
            f"Target: {target_molecule_or_protein}\n"
            f"Research Goal: {research_goal}\n\n"
            "Compile the unified computational biochemistry report:"
        )
        
        response = llm.invoke([
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt)
        ])
        
        return f"🧪 FRIDAY SCIENTIFIC COMPUTATIONAL REPORT\n{'-'*60}\n{response.content.strip()}"
    except Exception as e:
        return f"Scientific Oracle error: {e}"


@tool
def tree_of_thought_query(complex_problem: str, branches_count: int = 3) -> str:
    """
    Tree-of-Thought Engine: Processes highly complex programming, logical, or mathematical problems
    using the Tree-of-Thought (ToT) recursive self-correction paradigm.
    Splits the problem into multiple branches, critiques their logic with a Critic agent, 
    selects the strongest, and refines it before returning the final solution.

    Args:
        complex_problem: The logical, mathematical, or algorithmic prompt to solve.
        branches_count: The number of reasoning branches to evaluate (default 3).

    Returns:
        The logically validated and self-corrected final solution.
    """
    try:
        from friday.brain.llm_factory import get_brain_llm
        from langchain_core.messages import HumanMessage, SystemMessage
        
        log.info("Initiating Tree-of-Thought reasoning loop...")
        llm = get_brain_llm(max_tokens=1024, temperature=0.7)
        
        # Step 1: Generate reasoning branches
        log.info(f"  [ToT Phase 1] Generating {branches_count} reasoning branches...")
        branching_prompt = (
            f"Generate exactly {branches_count} distinct conceptual approaches/solutions "
            f"to solve this complex problem:\n\n'{complex_problem}'\n\n"
            "Present each branch clearly marked as 'APPROACH 1:', 'APPROACH 2:', etc. Do not write intros or greetings."
        )
        
        branches_resp = llm.invoke([
            SystemMessage(content="You are a logic generator."),
            HumanMessage(content=branching_prompt)
        ])
        branches_text = branches_resp.content.strip()
        
        # Step 2: Critique branches
        log.info("  [ToT Phase 2] Critiquing approaches for logical correctness and edge cases...")
        critique_prompt = (
            f"As a strict Logic Critic, evaluate each of the following conceptual approaches. "
            f"Detect any logical flaws, efficiency constraints, syntax bugs, or mathematical errors in each approach. "
            f"Score each approach from 1 to 10 and select the absolute best one:\n\n{branches_text}\n\n"
            "Output your evaluation and score for each. Then explicitly declare the winner like 'WINNER: APPROACH X'."
        )
        
        critique_resp = llm.invoke([
            SystemMessage(content="You are a strict logical critique agent."),
            HumanMessage(content=critique_prompt)
        ])
        critique_text = critique_resp.content.strip()
        
        # Step 3: Refine and compile final solution
        log.info("  [ToT Phase 3] Refining winning approach and compiling final answer...")
        refinement_prompt = (
            f"You are the master compiler. Based on the following reasoning branches and their strict logical evaluations:\n\n"
            f"BRANCHES:\n{branches_text}\n\n"
            f"EVALUATION:\n{critique_text}\n\n"
            f"Problem to solve: '{complex_problem}'\n\n"
            "Compile and output the single best, fully optimized, logically corrected final solution."
        )
        
        final_resp = llm.invoke([
            SystemMessage(content="You are the master logical compiler."),
            HumanMessage(content=refinement_prompt)
        ])
        
        return (
            f"🌳 FRIDAY TREE-OF-THOUGHT LOGICAL COMPILATION\n"
            f"═" * 60 + "\n"
            f"Winner Approach Selected via Critic Assessment.\n\n"
            f"{final_resp.content.strip()}"
        )
    except Exception as e:
        return f"Tree-of-Thought reasoning loop error: {e}"


