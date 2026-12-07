from src.common import config
from src.rag.answer import answer_from_docs
from src.rag.model import AnswerGenerationError
from src.retrieval import Retriever, get_embedder
from urllib.error import HTTPError
from src.rag.model import request_completion

def main():
    embedder = get_embedder("st", config.EMBEDDING_MODEL)
    retriever = Retriever.from_dir(config.INDEX_DIR, embedder)

    print("Type /quit to exit.")

    while True:
        try:
            question = input("\nYour question: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return

        if question.lower() == "/quit":
            return
        if not question:
            print("Please enter a question.")
            continue

        result = retriever.search(question)
        try:
            answer = answer_from_docs(result, complete=show_model_reply)
        except AnswerGenerationError as exc:
            error = exc.__cause__
            if isinstance(error, HTTPError):
                print(f"Ollama returned HTTP {error.code}")
                print(error.read().decode("utf-8", errors="replace"))
                continue
            raise

        print(answer)
        
def show_model_reply(system_prompt, payload):
    reply = request_completion(system_prompt, payload)
    print("\nRaw Ollama reply:", repr(reply))
    return reply

if __name__ == "__main__":
    main()
