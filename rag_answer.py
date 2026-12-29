import sys
from services.rag import rag_answer
sys.modules[__name__] = rag_answer  