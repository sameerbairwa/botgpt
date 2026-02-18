from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langchain_core.output_parsers import StrOutputParser
from app.utils.config import get_settings
from app.utils.logger import setup_logger
from typing import List, Dict, Any

settings = get_settings()
logger = setup_logger("llm_engine")

class LLMEngine:
    def __init__(self):
        self.llm = ChatOpenAI(
            model="gpt-4o-mini", 
            temperature=0.7,
            api_key=settings.OPENAI_API_KEY
        )
        self.summary_llm = ChatOpenAI(
            model="gpt-4o-mini",
            temperature=0.3, # Lower temp for summarization
            api_key=settings.OPENAI_API_KEY
        )

    def summarize_history(self, history_messages: List[Dict[str, str]]) -> str:
        """
        Summarizes a list of messages.
        """
        prompt = ChatPromptTemplate.from_messages([
            ("system", "Summarize the following conversation strictly and concisely."),
            ("user", "{history}")
        ])
        chain = prompt | self.summary_llm | StrOutputParser()
        
        formatted_history = "\n".join([f"{m['role']}: {m['content']}" for m in history_messages])
        summary = chain.invoke({"history": formatted_history})
        return summary

    def manage_context(self, history: List[Dict[str, str]]) -> List[Any]:
        """
        Implements Sliding Window & Summarization strategy.
        Rules:
        - If history > 10 messages:
          - Summarize the oldest (Total - 5) messages.
          - Keep the last 5 messages raw.
          - Return [SystemMessage(summary), ...last_5_messages]
        - Else:
          - Return all messages converted to LangChain format.
        """
        converted_history = []
        
        # Convert dicts to LangChain messages
        for msg in history:
            if msg['role'] == 'user':
                converted_history.append(HumanMessage(content=msg['content']))
            elif msg['role'] == 'assistant':
                converted_history.append(AIMessage(content=msg['content']))
        
        if len(history) > 10:
            # Sliding window: Keep last 5, summarize the rest
            recent_count = 5
            to_summarize = history[:-recent_count]
            recent_history = converted_history[-recent_count:]
            
            summary_text = self.summarize_history(to_summarize)
            logger.info("Context limit exceeded. Generated summary.")
            
            # Inject summary as System context or just prepend
            context = [SystemMessage(content=f"Previous conversation summary: {summary_text}")] + recent_history
            return context, summary_text
        
        return converted_history, None

    def generate_response(self, message: str, history: List[Dict[str, str]], context_chunks: List[str] = None) -> Dict[str, Any]:
        """
        Generates a response using Open Chat or RAG context.
        """
        # 1. Manage Context (History)
        context_messages, summary = self.manage_context(history)
        
        # 2. Prepare System Prompt
        system_instruction = "You are a helpful AI assistant."
        if context_chunks:
            # RAG Mode
            joined_context = "\n\n".join(context_chunks)
            system_instruction += f"\n\nContext information is below.\n---------------------\n{joined_context}\n---------------------\nAnswer based on the context."
        
        # 3. Construct Chain
        prompt = ChatPromptTemplate.from_messages([
            ("system", system_instruction),
            MessagesPlaceholder(variable_name="history"),
            ("user", "{input}")
        ])
        
        chain = prompt | self.llm | StrOutputParser()
        
        # 4. Invoke
        response = chain.invoke({
            "history": context_messages,
            "input": message
        })
        
        return {
            "response": response,
            "summary": summary
        }

llm_engine = LLMEngine()
