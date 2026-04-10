"""
Question Analyzer for Elasticsearch

This module provides question analysis functionality for Elasticsearch queries,
including field extraction, operation identification, and guideline generation.
"""

import json
import logging
import re
from typing import Dict, Any, List, Optional

from app.ai.llm.base import BaseNLPService
from app.ai.prompts.templates import PromptTemplateManager


class QuestionAnalyzer:
    """
    Question analyzer for Elasticsearch query generation.
    
    Analyzes user questions to identify:
    - Required fields/columns
    - Operation types (SEARCH, INSERT, UPDATE, DELETE, AGGREGATION)
    - Field types and query structure hints
    - Guidelines for query generation
    """

    def __init__(self, nlp_client: BaseNLPService):
        """
        Initialize question analyzer.
        
        Args:
            nlp_client (BaseNLPService): NLP client for AI analysis
        """
        self.logger = logging.getLogger(self.__class__.__name__)
        self.nlp_client = nlp_client
        self.prompt_manager = PromptTemplateManager()

    async def analyze_question(
            self,
            question: str,
            schema: Dict[str, Any],
            database_type: str = "elasticsearch"
    ) -> Dict[str, Any]:
        """
        Analyze a question and provide guidelines for Elasticsearch query generation.
        
        Args:
            question (str): User's natural language question
            schema (Dict[str, Any]): Elasticsearch index schema
            database_type (str): Database type (should be "elasticsearch")
            
        Returns:
            Dict[str, Any]: Analysis result containing:
                - explanation: Human-readable explanation
                - required_fields: List of required field names
                - field_types: Mapping of field names to types
                - allowed_operations: List of allowed operations
                - operation_type: Primary operation type
                - guidelines: Detailed guidelines for query generation
                - query_structure_hints: Hints about query structure
        """
        try:
            # Load prompt template for question explanation
            system_prompt_template = self.prompt_manager.get_template("elasticsearch_question_explanation", "system_prompt")
            user_prompt_template = self.prompt_manager.get_template("elasticsearch_question_explanation", "user_prompt")
            
            if not system_prompt_template or not user_prompt_template:
                raise ValueError("Elasticsearch question explanation template not found")
            
            # Format schema information
            schema_text = self._format_schema_for_prompt(schema)
            
            # Build prompts
            system_prompt = system_prompt_template.format(
                schema=schema_text
            )
            user_prompt = user_prompt_template.format(
                question=question
            )
            
            # Get AI analysis
            response = await self.nlp_client._call_api(
                user_prompt,
                system_prompt=system_prompt,
                temperature=0.3
            )
            
            # Debug: Log the AI response
            self.logger.info(f"🤖 AI response for question analysis: {response[:1000]}...")

            # Parse AI response
            analysis = self._parse_ai_response(response, schema)
            
            return {
                "success": True,
                "explanation": analysis.get("explanation", ""),
                "required_fields": analysis.get("required_fields", []),
                "field_types": analysis.get("field_types", {}),
                "allowed_operations": analysis.get("allowed_operations", []),
                "operation_type": analysis.get("operation_type", "SEARCH"),
                "guidelines": analysis.get("guidelines", ""),
                "query_structure_hints": analysis.get("query_structure_hints", {})
            }
            
        except Exception as e:
            self.logger.error(f"Question analysis error: {str(e)}", exc_info=True)
            # Fallback to basic analysis
            return self._fallback_analysis(question, schema)

    def _format_schema_for_prompt(self, schema: Dict[str, Any]) -> str:
        """
        Format schema information for prompt.
        
        Args:
            schema (Dict[str, Any]): Elasticsearch schema
            
        Returns:
            str: Formatted schema text
        """
        if not schema:
            return "No schema information available"
        
        schema_text = ""
        
        # Extract index name
        index_name = schema.get("index_name", schema.get("index", "unknown"))
        schema_text += f"Index Name: {index_name}\n\n"
        
        # Extract fields
        fields = schema.get("fields", schema.get("mappings", {}).get("properties", {}))
        
        if fields:
            schema_text += "Available Fields:\n"
            for field_name, field_info in fields.items():
                field_type = field_info.get("type", "unknown") if isinstance(field_info, dict) else str(field_info)
                schema_text += f"  - {field_name}: {field_type}\n"
        else:
            schema_text += "No fields information available\n"
        
        return schema_text

    def _parse_ai_response(self, response: str, schema: Dict[str, Any]) -> Dict[str, Any]:
        """
        Parse AI response to extract structured information.

        Args:
            response (str): AI response text
            schema (Dict[str, Any]): Schema for validation

        Returns:
            Dict[str, Any]: Parsed analysis result
        """
        self.logger.info(f"🔍 Parsing AI response: {response[:500]}...")

        # Try to extract JSON from response
        json_match = re.search(r'\{[^{}]*\}', response, re.DOTALL)
        if json_match:
            try:
                parsed = json.loads(json_match.group())
                self.logger.info(f"✅ Successfully parsed JSON from AI response: {parsed}")
                return parsed
            except json.JSONDecodeError as e:
                self.logger.info(f"❌ JSON parsing failed: {e}, json_match: {json_match.group()}")
                pass

        # Fallback: extract information from text
        self.logger.info("🔄 Falling back to text extraction")
        analysis = {
            "explanation": response[:500],
            "required_fields": self._extract_fields_from_text(response, schema),
            "field_types": {},
            "allowed_operations": self._extract_operations_from_text(response),
            "operation_type": self._identify_operation_type(response),
            "guidelines": response,
            "query_structure_hints": {}
        }

        self.logger.info(f"📋 Fallback analysis result: required_fields={analysis['required_fields']}, operations={analysis['allowed_operations']}")
        
        # Map field types from schema
        fields = schema.get("fields", schema.get("mappings", {}).get("properties", {}))
        for field in analysis["required_fields"]:
            if field in fields:
                field_info = fields[field]
                if isinstance(field_info, dict):
                    analysis["field_types"][field] = field_info.get("type", "text")
                else:
                    analysis["field_types"][field] = "text"
        
        return analysis

    def _extract_fields_from_text(self, text: str, schema: Dict[str, Any]) -> List[str]:
        """
        Extract field names from text with fuzzy matching for typos.

        Args:
            text (str): Text to analyze
            schema (Dict[str, Any]): Schema for validation

        Returns:
            List[str]: List of field names found
        """
        fields = []
        fields_dict = schema.get("fields", schema.get("mappings", {}).get("properties", {}))
        available_fields = list(fields_dict.keys()) if fields_dict else []

        # Split text into words and clean them
        words = re.findall(r'\b\w+\b', text.lower())

        for field in available_fields:
            field_lower = field.lower()

            # Exact match
            if field_lower in words:
                fields.append(field)
                continue

            # Fuzzy matching for typos (edit distance <= 2)
            for word in words:
                if self._levenshtein_distance(field_lower, word) <= 2 and len(field_lower) > 3:
                    fields.append(field)
                    break

            # Check for partial matches (field contains word or vice versa)
            for word in words:
                if len(word) > 3 and (word in field_lower or field_lower in word):
                    if field not in fields:  # Avoid duplicates
                        fields.append(field)
                    break

        return list(set(fields))  # Remove duplicates

    def _levenshtein_distance(self, s1: str, s2: str) -> int:
        """
        Calculate Levenshtein distance between two strings.

        Args:
            s1 (str): First string
            s2 (str): Second string

        Returns:
            int: Edit distance
        """
        if len(s1) < len(s2):
            return self._levenshtein_distance(s2, s1)

        if len(s2) == 0:
            return len(s1)

        previous_row = list(range(len(s2) + 1))
        for i, c1 in enumerate(s1):
            current_row = [i + 1]
            for j, c2 in enumerate(s2):
                insertions = previous_row[j + 1] + 1
                deletions = current_row[j] + 1
                substitutions = previous_row[j] + (c1 != c2)
                current_row.append(min(insertions, deletions, substitutions))
            previous_row = current_row

        return previous_row[-1]

    def _extract_operations_from_text(self, text: str) -> List[str]:
        """
        Extract operation types from text with improved keyword matching.

        Args:
            text (str): Text to analyze

        Returns:
            List[str]: List of operations found
        """
        operations = []
        text_lower = text.lower()

        operation_keywords = {
            "SEARCH": ["search", "find", "show", "get", "list", "display", "retrieve", "who", "what", "which", "where"],
            "INSERT": ["insert", "add", "create", "new"],
            "UPDATE": ["update", "modify", "change", "edit", "set"],
            "DELETE": ["delete", "remove", "drop"],
            "AGGREGATION": ["count", "sum", "avg", "average", "min", "max", "aggregate", "group", "how many"]
        }

        for op, keywords in operation_keywords.items():
            if any(keyword in text_lower for keyword in keywords):
                operations.append(op)

        # Default to SEARCH if no operations found
        return operations if operations else ["SEARCH"]

    def _identify_operation_type(self, text: str) -> str:
        """
        Identify primary operation type from text.
        
        Args:
            text (str): Text to analyze
            
        Returns:
            str: Primary operation type
        """
        text_lower = text.lower()
        
        if any(kw in text_lower for kw in ["insert", "add", "create new"]):
            return "INSERT"
        elif any(kw in text_lower for kw in ["update", "modify", "change", "set"]):
            return "UPDATE"
        elif any(kw in text_lower for kw in ["delete", "remove"]):
            return "DELETE"
        elif any(kw in text_lower for kw in ["count", "sum", "avg", "aggregate"]):
            return "AGGREGATION"
        else:
            return "SEARCH"

    def _fallback_analysis(self, question: str, schema: Dict[str, Any]) -> Dict[str, Any]:
        """
        Fallback analysis when AI analysis fails.
        
        Args:
            question (str): User question
            schema (Dict[str, Any]): Schema information
            
        Returns:
            Dict[str, Any]: Basic analysis result
        """
        fields = schema.get("fields", schema.get("mappings", {}).get("properties", {}))
        available_fields = list(fields.keys()) if fields else []
        
        return {
            "success": True,
            "explanation": f"User wants to query: {question}",
            "required_fields": self._extract_fields_from_text(question, schema),
            "field_types": {f: fields[f].get("type", "text") if isinstance(fields[f], dict) else "text" 
                          for f in available_fields[:5]},
            "allowed_operations": self._extract_operations_from_text(question),
            "operation_type": self._identify_operation_type(question),
            "guidelines": "Use the schema fields to generate the query. Follow Elasticsearch DSL format.",
            "query_structure_hints": {}
        }

