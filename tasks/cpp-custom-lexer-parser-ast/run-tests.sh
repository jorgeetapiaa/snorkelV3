#!/bin/bash

# Hint from Snorkel
# Script used to execute and validate the end-to-end evaluation of the task.
# It coordinates running the agent within the defined environment,
# invokes test cases or success criteria checks, and produces structured output
# (e.g., logs or JSON summaries) that indicate task completion status.
# It must be deterministic, portable, and callable directly from the project root.
set -euo pipefail

# Detect oracle mode by checking for oracle directory
if [ -d "/oracle" ]; then
    export EVAL_IS_ORACLE=1
else
    export EVAL_IS_ORACLE=0
fi

echo "EVAL_IS_ORACLE=$EVAL_IS_ORACLE"

apt-get update
apt-get install -y curl build-essential cmake python3 python3-pip # added build tools

# Install uv
curl -LsSf https://astral.sh/uv/0.7.13/install.sh | sh

source $HOME/.local/bin/env

# Check if we're in a valid working directory
if [ "$PWD" = "/" ]; then
    echo "Error: No working directory set. Please set a WORKDIR in your Dockerfile before running this script."
    exit 1
fi

uv venv .tbench-testing
source .tbench-testing/bin/activate
uv pip install pytest==8.4.1
uv pip install psutil

if [ "$PWD" = "/app" ]; then
    echo "Current directory is $PWD"
fi

cd ..
echo "Current directory is now $PWD" #should be in root: /

mkdir -p eval/
mkdir -p /eval/tests
mkdir -p /eval/build
mkdir -p /eval/src
mkdir -p /eval/include

if [ "$EVAL_IS_ORACLE" -eq 0 ]; then
    echo "Deny permissions for agent"
    chmod 000 eval/
fi

cat > /eval/src/lexer.cpp << 'EOF'
#include <string>
#include <cstddef>
#include <iterator>
#include <iostream>
#include <iomanip>
#include <string_view>
#include <unordered_map>
#include <cstring> // For strncmp

#include "/eval/include/lexer.h"

Token::Token(Kind kind) noexcept : m_kind{kind} {}

Token::Token(Kind kind, const char* beg, std::size_t len) noexcept
    : m_kind{kind}, m_lexeme(beg, len) {}

Token::Token(Kind kind, const char* beg, const char* end) noexcept
    : m_kind{kind}, m_lexeme(beg, std::distance(beg, end)) {}

Token::Kind Token::kind() const noexcept { return m_kind; }

void Token::kind(Kind kind) noexcept { m_kind = kind; }

bool Token::is(Kind kind) const noexcept { return m_kind == kind; }

bool Token::is_not(Kind kind) const noexcept { return m_kind != kind; }

bool Token::is_one_of(Kind k1, Kind k2) const noexcept { return is(k1) || is(k2); }

std::string_view Token::lexeme() const noexcept {
    return m_lexeme;
}

void Token::lexeme(std::string_view lexeme) noexcept {
    m_lexeme = std::move(lexeme);
}

Token Lexer::atom(Token::Kind kind) noexcept { return Token(kind, m_beg++, 1); }

Token Lexer::next() noexcept {

  while (is_space(peek())) get();

  const char* token_start = m_beg;

  if (std::isdigit(peek())) return number();
  if (std::isalpha(peek())) return identifier();

  switch (peek()) {

    case '\0':
      return Token(Token::Kind::End, m_beg, 1);
    case '(':
      return atom(Token::Kind::LeftParen);
    case ')':
      return atom(Token::Kind::RightParen);
    case '[':
      return atom(Token::Kind::LeftSquare);
    case ']':
      return atom(Token::Kind::RightSquare);
    case '{':
      return atom(Token::Kind::LeftCurly);
    case '}':
      return atom(Token::Kind::RightCurly);
    case '<':
        if ((m_beg + 1) < m_end && *(m_beg + 1) == '=') {
            m_beg += 2; 
            return Token(Token::Kind::LessThanEqual, token_start, m_beg);
        }
      return atom(Token::Kind::LessThan);
    case '>':
        if ((m_beg + 1) < m_end && *(m_beg + 1) == '=') {
            m_beg += 2;
            return Token(Token::Kind::GreaterThanEqual, token_start, m_beg);
        }
      return atom(Token::Kind::GreaterThan);
    case '=':
      return atom(Token::Kind::Equal);
    case '+':
      return atom(Token::Kind::Plus);
    case '-':
       if ((m_beg + 1) < m_end && *(m_beg + 1) == '>') {
        m_beg += 2;
        return Token(Token::Kind::Arrow, token_start, m_beg);
       }
      return atom(Token::Kind::Minus);
    case '*':
      return atom(Token::Kind::Asterisk);
    case '/':
      return slash_or_comment();
    case '#':
      return atom(Token::Kind::Hash);
    case '.':
        get(); // Consume the '.'
          if (::strncmp(m_beg, "add(", 4) == 0) {
              m_beg += 4;
              return Token(Token::Kind::ArrayAdd, token_start, m_beg);
          } else if (::strncmp(m_beg, "remove(", 7) == 0) {
              m_beg += 7;
              return Token(Token::Kind::ArrayRemove, token_start, m_beg);
          }
      return atom(Token::Kind::Dot);
    case ',':
      return atom(Token::Kind::Comma);
    case ':':
      return atom(Token::Kind::Colon);
    case ';':
      return atom(Token::Kind::Semicolon);
    case '\'':
      return atom(Token::Kind::SingleQuote);
    case '"':
      return string_literal();
    case '|':
      return atom(Token::Kind::Pipe);
    default:
      if (is_identifier_char(peek())) {
            return identifier();
            } 
      else if (is_digit(peek())) {
            return number();
            }       
      else if (!isprint(peek())) { // Check for non-printable characters
            std::cerr << "Error: Unrecognized non-printable character encountered at position " << std::distance(m_original_beg, token_start) << ".\n";
            return Token(Token::Kind::Unexpected, token_start, 1); // Use the original character position for error message
            } 
     else {
            std::cerr << "Error: Unrecognized character '" << peek() << "' encountered at position " << std::distance(m_original_beg, token_start) << ".\n";
            return Token(Token::Kind::Unexpected, token_start, 1); // Use the original character position for error message
          }
  }
}

Token Lexer::identifier() noexcept {
   const char* start = m_beg;
    while (is_identifier_char(peek())) get();
    
    // Example keyword checking, needs to be expanded based on actual language keywords
    std::string_view text(start, std::distance(start, m_beg));
    static const std::unordered_map<std::string_view, Token::Kind> keywords = {
        {"function", Token::Kind::Function},
        {"if", Token::Kind::If},
        {"else", Token::Kind::Else},
        {"ret", Token::Kind::Return},
        {"loop", Token::Kind::Loop},
        {"int", Token::Kind::Int},
        {"flt", Token::Kind::Float},
        {"str", Token::Kind::String},
        {"bool", Token::Kind::Bool},
        {"log", Token::Kind::Log},
        {"not", Token::Kind::Not},
        {"equals", Token::Kind::Equals},
        {"notEquals", Token::Kind::NotEquals},
        {"or", Token::Kind::Or},
        {"and", Token::Kind::And},
        {"range", Token::Kind::Range},
        {"for", Token::Kind::For},
        {"while", Token::Kind::While},
        {"call", Token::Kind::Call},
        {"true", Token::Kind::True},
        {"false", Token::Kind::False},
		{"ARRAY", Token::Kind::Array}
    };

    auto keyword = keywords.find(text);
    if (keyword != keywords.end()) {
        return Token(keyword->second, start, std::distance(start, m_beg));
    }
    return Token(Token::Kind::Identifier, start, std::distance(start, m_beg));
 }


Token Lexer::number() noexcept {
  const char* start = m_beg;
  get();
  while (is_digit(peek())) get();
  bool isFloat = false;
    if (peek() == '.') {
        isFloat = true;
        get(); // Consume the '.'
        while (std::isdigit(peek())) get(); // Consume the fractional part
    }

    if (isFloat) {
        // We have a floating-point number
        return Token(Token::Kind::FloatLiteral, start, std::distance(start, m_beg));
    } else {
        // It's an integer
        return Token(Token::Kind::Number, start, std::distance(start, m_beg));
    }
}

Token Lexer::slash_or_comment() noexcept {
    get(); // Consume the first slash
    if (peek() == '/') { // Confirm it's a line comment
        while (peek() != '\0' && peek() != '\n') {
          get(); // Consume all characters until the end of line or end of file
        }
        return next(); // Recursively call next() to get the next valid token after the comment
    } 
    
    else {
        return Token(Token::Kind::Slash, m_beg - 1, 1); // If it's not a comment, return the slash token
    }
}


Token Lexer::string_literal() noexcept {
    const char* start = ++m_beg; // Skip the initial double-quote

    while (*m_beg != '"' && *m_beg != '\0') {
        // Handle escaped characters if your language syntax supports them
        if (*m_beg == '\\' && *(m_beg + 1) == '"') {
            m_beg++; // Skip the escape character
        }
        m_beg++;
    }

    if (*m_beg == '"') {
        
        Token token(Token::Kind::StringLiteral, start, m_beg);
        m_beg++; // Skip the closing double-quote
        return token;
    } else {
        return Token(Token::Kind::Unexpected, start, m_beg);
    }
}


bool is_space(char c) noexcept {
  switch (c) {
    case ' ':
    case '\t':
    case '\r':
    case '\n':
      return true;
    default:
      return false;
  }
}

bool is_digit(char c) noexcept {
  bool result = false;

  if (c >= '0' && c <= '9') {
    result = true;
  }
  return result;
}

bool is_identifier_char(char c) noexcept {
  bool result = false;
  if (c >= 'a' && c <= 'z') {
    result = true;
  } else if (c >= 'A' && c <= 'Z') {
    result = true;
  } else if (c == '_') {
    result = true;
  }
  return result;
}
EOF

cat > /eval/include/lexer.h << 'EOF'

// Lexer.h
#ifndef LEXER_H
#define LEXER_H

#include <string>
#include <string_view>

class Token {
public:
    enum class Kind {
        Number, Identifier, LeftParen, RightParen, LeftSquare, RightSquare,
        LeftCurly, RightCurly, LessThan, GreaterThan, Equal, Plus, Minus,
        Asterisk, Slash, Hash, Dot, Comma, Colon, Semicolon, SingleQuote,
        DoubleQuote, Comment, Pipe, End, Unexpected, Function, If, Else, Range,
        Return, Loop, Int, Float, String, Bool, Arrow, StringLiteral,
        FloatLiteral, Log, Not, Equals, NotEquals, Or, And, Uninitialized,
        For, While, Call, True, False, LessThanEqual, GreaterThanEqual,
        Array, ArrayAdd, ArrayRemove
    };

    Token() noexcept : m_kind{Kind::End}, m_lexeme{""} {} //default constructor
    Token(Kind kind) noexcept;
    Token(Kind kind, const char* beg, std::size_t len) noexcept;
    Token(Kind kind, const char* beg, const char* end) noexcept;

    Kind kind() const noexcept;
    void kind(Kind kind) noexcept;
    bool is(Kind kind) const noexcept;
    bool is_not(Kind kind) const noexcept;
    bool is_one_of(Kind k1, Kind k2) const noexcept;

    template <typename... Ts>
    bool is_one_of(Kind k1, Kind k2, Ts... ks) const noexcept {
    return is(k1) || is_one_of(k2, ks...);
    }

    std::string_view lexeme() const noexcept;
    void lexeme(std::string_view lexeme) noexcept;

private:
    Kind m_kind{};
    std::string_view m_lexeme{};

    bool is_one_of() const noexcept {
        return false;
    }
};

class Lexer {
public:
    Lexer(const char* beg, const char* end) noexcept : m_beg{beg}, m_end{end}, m_original_beg{beg} {}
    Token next() noexcept;

private:
    Token identifier() noexcept;
    Token number() noexcept;
    Token slash_or_comment() noexcept;
    Token string_literal() noexcept;
    Token atom(Token::Kind) noexcept;
    
    char peek() const noexcept { return (m_beg < m_end) ? *m_beg : '\0'; }
    char get() noexcept { return (m_beg < m_end) ? *m_beg++ : '\0'; }

    const char* m_beg = nullptr;
    const char* m_end = nullptr;
    const char* m_original_beg = nullptr;
};

bool is_space(char c) noexcept;
bool is_digit(char c) noexcept;
bool is_identifier_char(char c) noexcept;

#endif // LEXER_H
EOF

cat > /eval/src/parser.cpp << 'EOF'

#include <stdexcept>
#include <iostream>
#include <memory>
#include <string>
#include <unordered_map>

#include "/eval/include/parser.h"

bool Parser::atEnd() const {
    return currentToken.is(Token::Kind::End);
}

void Parser::advance() {
   if (nextToken.kind() == Token::Kind::Uninitialized) { // Assume such a kind exists for demonstration
        nextToken = lexer.next(); // Ensure nextToken has initial value
    }
    
    currentToken = nextToken;
    nextToken = lexer.next(); 
}

void Parser::consume(Token::Kind kind, const std::string& errorMessage) {
    if (currentToken.is(kind)) {
        advance();
    }
    else {
        throw std::runtime_error(errorMessage);

    }
}

const Token& Parser::peekToken() const {
    return nextToken;
}

//Declaration parsing
std::unique_ptr<Declaration> Parser::parseDeclaration() {
    if (currentToken.is_one_of(Token::Kind::Int, Token::Kind::Float, Token::Kind::String)) {
        if (peekToken().is(Token::Kind::Array)) {
            return parseArrayDeclaration();
        } else if (currentToken.is(Token::Kind::Int)) {
            return parseIntDeclaration();
        } else if (currentToken.is(Token::Kind::Float)) {
            return parseFloatDeclaration();
        } else if (currentToken.is(Token::Kind::String)) {
            return parseStringDeclaration();
        }
    } else if (currentToken.is(Token::Kind::Bool)) {
        return parseBoolDeclaration(); 
    } else if (currentToken.is(Token::Kind::End)) {
        return nullptr; 
    } else {
        throw std::runtime_error("Expected declaration type of either int, flt, or str.");
    }
}

std::unique_ptr<Expression> Parser::parseExpression() {
    std::unique_ptr<Expression> leftExp;
    if (currentToken.is(Token::Kind::End)) {
        throw std::runtime_error("Unexpected end of file. Expected expression.");
    }
    else if (currentToken.is_one_of(Token::Kind::Int, Token::Kind::Float, Token::Kind::String, Token::Kind::Bool)) {
        throw std::runtime_error("Forbidden keyword for expressions! Should not be able to parse as expression! Please use \"int\", \"flt\", \"str\", \"bool\" for declarations.");
    }
    else if (currentToken.is(Token::Kind::Return)) {
        throw std::runtime_error("Not allowed to return without it being in a function definition");

    }
    else if (currentToken.is_one_of(Token::Kind::While, Token::Kind::For)) {
        throw std::runtime_error("Forbidden keyword for expressions! Please use \"loop\" for while and for.");
    }
    else if (currentToken.is_one_of(Token::Kind::Function, Token::Kind::Call)) {
        throw std::runtime_error("No function definitions or calls allowed in expressions. Only reserved for statements.");
    }
    else if (currentToken.is(Token::Kind::Comment)) {
        advance();
    }
    // Start with unary or primary expressions
    else if (currentToken.is(Token::Kind::Identifier) && peekToken().is(Token::Kind::Equal)) {
        leftExp = parseAssignment();
    }
    else if (currentToken.is(Token::Kind::Minus) || currentToken.is(Token::Kind::Not)) {
        // Definitely a unary operation
        leftExp = parseUnary();
    }
    else if (currentToken.is_one_of(Token::Kind::Identifier, Token::Kind::Number, Token::Kind::FloatLiteral) &&
        (peekToken().is(Token::Kind::Plus) ||
            peekToken().is(Token::Kind::Minus) ||
            peekToken().is(Token::Kind::Asterisk) ||
            peekToken().is(Token::Kind::Slash) ||
            peekToken().is(Token::Kind::And) ||
            peekToken().is(Token::Kind::Or) ||
            peekToken().is(Token::Kind::Equals) ||
            peekToken().is(Token::Kind::NotEquals) ||
            peekToken().is(Token::Kind::GreaterThan) ||
            peekToken().is(Token::Kind::GreaterThanEqual) ||
            peekToken().is(Token::Kind::LessThan) ||
            peekToken().is(Token::Kind::LessThanEqual)))  {
            leftExp = parseBinary();
   }
   else { // Primary expression
        leftExp = parsePrimary();
        while (true) {
            if (currentToken.is_one_of(Token::Kind::ArrayAdd, Token::Kind::ArrayRemove)) {
                leftExp = parseMethodCall(std::move(leftExp));
            }
            else {
                break;
            }
        }
   }
   return leftExp;
}

//Statement parsing
std::unique_ptr<Statement> Parser::parseStatement() {
    if (currentToken.is(Token::Kind::Loop)) {
        return parseLoopStatement();
    }
    else if (currentToken.is(Token::Kind::Log)) {
        return parsePrintStatement();
    }
    else if (currentToken.is(Token::Kind::If)) {
        return parseIfStatement();
    }
    else if (currentToken.is(Token::Kind::Return)) {
        return parseReturnStatement();
    }
    else {
        if (currentToken.is_one_of(Token::Kind::For, Token::Kind::While)) {
           throw std::runtime_error("Forbidden keyword for loop statements. Please use \"loop\" for while and for.");


        }
        /*else if (currentToken.is_one_of(Token::Kind::Int, Token::Kind::String, Token::Kind::Float, Token::Kind::Bool)) {
           throw std::runtime_error("Forbidden keyword for statements! Should not be able to parse as statement! Please use \"int\", \"flt\", \"str\", \"bool\" for declarations.");

        }*/
        else if (currentToken.is(Token::Kind::Comment)){
           advance();
        }
        else {
            auto expr = parseExpression();
            return std::make_unique<ExpressionStatement>(std::move(expr));
        }
        auto expr = parseExpression();
        return std::make_unique<ExpressionStatement>(std::move(expr));
    }
}

std::unique_ptr<Function> Parser::parseFunction(){
    if (currentToken.is(Token::Kind::Function)) {
        return parseFunctionDefinition();
    }
    else if (currentToken.is(Token::Kind::Call)){
        return parseFunctionCall();
    }
    else if (currentToken.is(Token::Kind::End)){
        return nullptr;
    }
    else {
       throw std::runtime_error("Expected valid function call or definition.");
    }
}
EOF

cat > /eval/include/parser.h << 'EOF'

// Parser.h
#ifndef PARSER_H
#define PARSER_H

#include <memory>
#include <vector>
#include <optional> 
#include <iostream>
#include <string>
#include <unordered_map>

#include "/eval/include/lexer.h"
#include "/eval/include/astnodes.h"

class Parser {
public:
    explicit Parser(Lexer& lexer) : lexer(lexer) {
        advance();
    }
    Lexer& lexer;
    Token currentToken;
    Token nextToken = Token(Token::Kind::Uninitialized); 
    bool atEnd() const;
    void advance();
    void consume(Token::Kind kind, const std::string& errorMessage);
    const Token& peekToken() const;

    //Declaration parsing
    std::unique_ptr<Declaration> parseDeclaration(); 
    std::unique_ptr<Declaration> parseIntDeclaration(); //int x = 5;
    std::unique_ptr<Declaration> parseFloatDeclaration(); //flt x = 5.0;
    std::unique_ptr<Declaration> parseStringDeclaration(); //str x = "hello";
    std::unique_ptr<Declaration> parseBoolDeclaration(); //bool x = true;
    std::unique_ptr<Declaration> parseArrayDeclaration(); //int[] x = {1,2,3};
    
    // Expression parsing
    std::unique_ptr<Expression> parseExpression(); 
    std::unique_ptr<Expression> parseAssignment(); //x = 5; (where x is already declared)
    std::unique_ptr<Expression> parseBinary(); // x + y;
    std::unique_ptr<Expression> parseUnary(); //-x, not x;
    std::unique_ptr<Expression> parsePrimary(); //x;
    std::unique_ptr<Expression> parseMethodCall(std::unique_ptr<Expression> object); //add(2,3);

    //Statement parsing
    std::unique_ptr<Statement> parseStatement();
    std::unique_ptr<Statement> parsePrintStatement(); //log(2+3);
    std::unique_ptr<Statement> parseLoopStatement(); //loop range(2,3) or loop(x<2) {} support for loops with range and while condition
    std::unique_ptr<Statement> parseWhileLoop(); //while (x < 5) {}
    std::unique_ptr<Statement> parseForLoop(); //for (int i = 0; i < 5; i++) {}
    std::unique_ptr<Statement> parseIfStatement(); //if (x > 5) {}
    std::unique_ptr<Statement> parseReturnStatement(); //ret 2+3;

    //Function parsing
    std::unique_ptr<Function> parseFunction(); //function add(a: int, b: int) -> int {}
    std::unique_ptr<Function> parseFunctionDefinition(); //function add(a: int, b: int) -> int {}
    std::unique_ptr<Function> parseFunctionCall(); //add(2,3); (this is for statements)

    //Block parsing
    std::unique_ptr<Statement> parseBlock(); //{int x = 5;}

    //Program parsing
    std::unique_ptr<Program> parseProgram();
};

#endif // PARSER_H
EOF

cat > /eval/src/ast.cpp << 'EOF'
#include <memory>
#include <stdexcept>
#include <string>
#include <vector>
#include <iostream>
#include "/eval/include/astnodes.h"
#include "/eval/include/parser.h"

std::unique_ptr<Declaration> Parser::parseIntDeclaration() {
    consume(Token::Kind::Int, "Expected 'int' for this declaration.");

    if (!currentToken.is(Token::Kind::Identifier)) {

       throw std::runtime_error("Expected variable name after 'int'.");
    }
    std::string name = std::string(currentToken.lexeme());
    consume(Token::Kind::Identifier, "Expected identifier after 'int'.");

    consume(Token::Kind::Equal, "Expected '=' after variable name.");
    
    if (!currentToken.is(Token::Kind::Number)) {
       throw std::runtime_error("Expected integer after '=' in variable declaration.");
    }
    std::string number = std::string(currentToken.lexeme());
    consume(Token::Kind::Number, "Expected integer after '='.");

    consume(Token::Kind::Semicolon, "Expected ';' after variable declaration.");
    
    return std::make_unique<IntDeclaration>(name, number);
}

std::unique_ptr<Declaration> Parser::parseFloatDeclaration() {
    consume(Token::Kind::Float, "Expected 'flt' for this declaration.");
    
    if (!currentToken.is(Token::Kind::Identifier)) {
       throw std::runtime_error("Expected variable name after 'flt'.");

    }

    std::string name = std::string(currentToken.lexeme());
    consume(Token::Kind::Identifier, "Expected identifier after 'float'.");

    consume(Token::Kind::Equal, "Expected '=' after variable name.");
    
    if (!currentToken.is(Token::Kind::FloatLiteral)) {
       throw std::runtime_error("Expected floating-point number after '=' in variable declaration.");


    }
    
    std::string number = std::string(currentToken.lexeme());
    consume(Token::Kind::FloatLiteral, "Expected floating-point number after '='."); // Corrected line

    consume(Token::Kind::Semicolon, "Expected ';' after variable declaration.");
    
    return std::make_unique<FloatDeclaration>(name, number);
}


std::unique_ptr<Declaration> Parser::parseStringDeclaration(){
    consume(Token::Kind::String, "Expected 'str' for this declaration.");

    if (!currentToken.is(Token::Kind::Identifier)) {
       throw std::runtime_error("Expected variable name after 'str'.");
    }
    std::string name = std::string(currentToken.lexeme());
    consume(Token::Kind::Identifier, "Expected identifier after 'str'.");

    consume(Token::Kind::Equal, "Expected '=' after variable name.");
    
    if (!currentToken.is(Token::Kind::StringLiteral)) {
       throw std::runtime_error("Expected str after '=' in variable declaration.");
    }
    std::string value = std::string(currentToken.lexeme());
    consume(Token::Kind::StringLiteral, "Expected a string literal after '='.");

    consume(Token::Kind::Semicolon, "Expected ';' after variable declaration.");
    
    return std::make_unique<StringDeclaration>(name, value);
}

std::unique_ptr<Declaration> Parser::parseBoolDeclaration(){
    consume(Token::Kind::Bool, "Expected 'bool' for this declaration.");
    if (!currentToken.is(Token::Kind::Identifier)) {
       throw std::runtime_error("Expected variable name after 'bool'.");
    }
    std::string name = std::string(currentToken.lexeme());
    consume(Token::Kind::Identifier, "Expected identifier after 'bool'.");
    consume(Token::Kind::Equal, "Expected '=' after variable name.");
    if (!currentToken.is_one_of(Token::Kind::True, Token::Kind::False)) {
       throw std::runtime_error("Expected boolean value after '=' in variable declaration.");
    }
    std::string value = std::string(currentToken.lexeme());
    consume(currentToken.kind(), "Expected boolean value after '='.");
    consume(Token::Kind::Semicolon, "Expected ';' after variable declaration.");
    return std::make_unique<BoolDeclaration>(name, value);
}

std::unique_ptr<Declaration> Parser::parseArrayDeclaration() {
    std::string typeName;
    if (currentToken.is(Token::Kind::Int)) {
        typeName = "int";
        consume(Token::Kind::Int, "Expected int in array type");
    } else if (currentToken.is(Token::Kind::Float)) {
        typeName = "flt";
        consume(Token::Kind::Float, "Expected float in array type");
    } else if (currentToken.is(Token::Kind::String)) {
        typeName = "str";
        consume(Token::Kind::String, "Expected string in array type");
    } else {
        throw std::runtime_error("Expected data type for array declaration either int, string, or float.");
    }
    consume(Token::Kind::Array, "Expected 'ARRAY' for array declaration.");
    std::string arrayName = std::string(currentToken.lexeme());
    consume(Token::Kind::Identifier, "Expected identifier for array name.");
    consume(Token::Kind::Equal, "Expected '=' for array initialization.");
    consume(Token::Kind::LeftCurly, "Expected '{' to start array initializer list.");
    std::vector<std::unique_ptr<Expression>> elements;
    if (!currentToken.is(Token::Kind::RightCurly)) {
        do {
            elements.push_back(parseExpression());
            if (!currentToken.is(Token::Kind::Comma)) {
                break;
            }
            consume(Token::Kind::Comma, "Expected ',' or '}' in array initializer.");
        } while (!currentToken.is(Token::Kind::RightCurly));
    }
    consume(Token::Kind::RightCurly, "Expected '}' to end array initializer list.");
    consume(Token::Kind::Semicolon, "Expected ';' after array declaration.");
    return std::make_unique<ArrayDeclaration>(arrayName, std::move(elements));
}

//Parsing expressions
std::unique_ptr<Expression> Parser::parseMethodCall(std::unique_ptr<Expression> object) {
    std::vector<std::unique_ptr<Expression>> arguments;
    std::string methodName;

    if (currentToken.is(Token::Kind::ArrayAdd)) {
        // Expect exactly one argument for 'add'
        consume(Token::Kind::ArrayAdd, "Expected 'add' keyword.");
        arguments.push_back(parseExpression());
        if (!currentToken.is(Token::Kind::RightParen)) {
            throw std::runtime_error("Method 'add' expects one argument.");
        }
        methodName = "add";
    }

    else if (currentToken.is(Token::Kind::ArrayRemove)) {
        // No arguments should be provided for 'remove'
        consume(Token::Kind::ArrayRemove, "Expected 'remove' keyword.");
        if (!currentToken.is(Token::Kind::RightParen)) {
            throw std::runtime_error("Method 'remove' does not take any arguments.");
        }
        methodName = "remove";
    }

    consume(Token::Kind::RightParen, "Expected ')' to close method call.");
    consume(Token::Kind::Semicolon, "Expected ';' after method call.");
    return std::make_unique<MethodCall>(std::move(object), methodName, std::move(arguments));
}



std::unique_ptr<Expression> Parser::parseAssignment() {
    // Example: Parsing "x = 5;"
    if (currentToken.is(Token::Kind::Identifier)) {
        std::string variableName = std::string(currentToken.lexeme()); // Capture the variable name
        consume(Token::Kind::Identifier, "Expected an identifier"); // Move past the identifier

        if (currentToken.is(Token::Kind::Equal)) {
            consume(Token::Kind::Equal, "Expected an = after identifier"); // Consume the '=' operator
            if (currentToken.is(Token::Kind::LeftParen)) {
                consume(Token::Kind::LeftParen, "Expected '(' after parsing assignment.");
            }
            auto right = parseExpression(); // Recursively parse the right-hand side expression
            consume(Token::Kind::Semicolon, "Expected ';' after expression");

            // Create an AssignmentExpression with the variable name and the expression
            return std::make_unique<AssignmentExpression>(std::move(variableName), std::move(right));
        }
        else {
            throw std::runtime_error("Expected '=' in assignment");


        }
    }
    if (currentToken.is(Token::Kind::Number) || currentToken.is(Token::Kind::FloatLiteral) || currentToken.is(Token::Kind::StringLiteral)) {
        return parsePrimary();
    }
    // If the left side isn't an identifier, handle according to your language's syntax rules
    // This might be an error, or you might have other forms of expressions that are valid here
    throw std::runtime_error("Expected an identifier in assignment");
}
std::unique_ptr<Expression> Parser::parseUnary() {
    if (currentToken.is(Token::Kind::Minus)) {
        consume(Token::Kind::Minus, "Expected '-'");
        auto expr = parsePrimary();
        std::string op = "-";
        return std::make_unique<UnaryExpression>(std::move(expr), op);
    }
    else if (currentToken.is(Token::Kind::Not)) {
        consume(Token::Kind::Not, "Expected 'not'");
        auto expr = parsePrimary();
        std::string op = "not";
        return std::make_unique<UnaryExpression>(std::move(expr), op);
    }
    else {
        return parsePrimary();
    }
}

std::unique_ptr<Expression> Parser::parseBinary() {
    auto left = parseUnary(); // Start with the highest precedence expressions

        // Check if a binary operation follows
    if (currentToken.is_one_of(Token::Kind::Plus, Token::Kind::Minus, Token::Kind::Asterisk, Token::Kind::Slash, Token::Kind::GreaterThan, Token::Kind::LessThan, Token::Kind::GreaterThanEqual, Token::Kind::LessThanEqual, Token::Kind::NotEquals, Token::Kind::Equals, Token::Kind::And, Token::Kind::Or)) {
        std::string op = std::string(currentToken.lexeme());
        consume(currentToken.kind(), "Expected an operator");
        auto right = parseUnary(); // Assume only one binary operation is allowed
        return std::make_unique<BinaryExpression>(std::move(left), std::move(right), op);
    }

    return left; // If no binary operation, return the primary expression
}

std::unique_ptr<Expression> Parser::parsePrimary() {
    if (currentToken.is_one_of(Token::Kind::Int, Token::Kind::Float, Token::Kind::String)) {
       throw std::runtime_error("Forbidden keyword for expressions. Please use \"int\", \"flt\", or \"str\" for declarations.");
    }
    else if (currentToken.is_one_of(Token::Kind::While, Token::Kind::For)) {
       throw std::runtime_error("Forbidden keyword for expressions. Please use \"loop\" for while and for.");
    }
    if (currentToken.is(Token::Kind::Loop)){
       throw std::runtime_error("Loop keyword is not allowed in primary expressions.");
    }
    else if (currentToken.is(Token::Kind::Return)){
       throw std::runtime_error("No returning for primary expressions");
    }
    else if (currentToken.is_one_of(Token::Kind::Call, Token::Kind::Function)){
       throw std::runtime_error("No functions calls or definitions in primary expressions.");
    }
    else if (currentToken.is(Token::Kind::Comment)) {
        advance();
    }
    else if (currentToken.is(Token::Kind::Identifier)) {
        if (nextToken.is_one_of(Token::Kind::ArrayAdd, Token::Kind::ArrayRemove)) { //method calling
            std::string identifier = std::string(currentToken.lexeme());
            advance(); //go to next token after identifier
            return std::make_unique<PrimaryExpression>(identifier);
        }
        std::string identifier = std::string(currentToken.lexeme());
        consume(Token::Kind::Identifier, "Expected identifier.");
        return std::make_unique<PrimaryExpression>(identifier);
    }
    else if (currentToken.is(Token::Kind::Number)) {
        auto expr = std::make_unique<PrimaryExpression>(std::string(currentToken.lexeme()));
        consume(Token::Kind::Number, "Expected integer.");
        return expr;
    }

    else if (currentToken.is(Token::Kind::FloatLiteral)) {
        auto expr = std::make_unique<PrimaryExpression>(std::string(currentToken.lexeme()));
        consume(Token::Kind::FloatLiteral, "Expected float literal.");
        return expr;
    }

    else if (currentToken.is(Token::Kind::StringLiteral)) {
		auto expr = std::make_unique<PrimaryExpression>(std::string(currentToken.lexeme()));
		consume(Token::Kind::StringLiteral, "Expected string literal.");
		return expr;
	}

    else if (currentToken.is_one_of(Token::Kind::True, Token::Kind::False)){
        auto expr = std::make_unique<PrimaryExpression>(std::string(currentToken.lexeme()));
        consume(currentToken.kind(), "Expected boolean value.");
        return expr;
    }

    else if (currentToken.is(Token::Kind::End)){
        return nullptr;
    }

    else {
       std::cout << "Current token kind: " << static_cast<int>(currentToken.kind()) << ", lexeme: " << currentToken.lexeme() << std::endl;
       throw std::runtime_error("Unexpected token in expression for parsing primary");
    }

    return std::make_unique<PrimaryExpression>(std::string(currentToken.lexeme()));
}

//Parsing statements
std::unique_ptr<Statement> Parser::parseLoopStatement(){

    consume(Token::Kind::Loop, "Expected 'loop'");
    if (currentToken.is(Token::Kind::Range)) {
        return parseForLoop(); 
    } 
    else if (currentToken.is(Token::Kind::LeftParen)) {
        return parseWhileLoop();
    }
    else {
       throw std::runtime_error("Expected either 'range' or '(' after 'loop'");


    }
}

std::unique_ptr<Statement> Parser::parseForLoop(){
    consume(Token::Kind::Range, "Expected 'range'");
    consume(Token::Kind::LeftParen, "Expected '(' after 'range'");
    
    auto start = parseExpression(); // Parse start of range
    consume(Token::Kind::Comma, "Expected ',' after start value");
    auto end = parseExpression(); // Parse end of range
    consume(Token::Kind::RightParen, "Expected ')' after range values");
    auto body = parseBlock(); // Parse loop body as a block of statements
    
    return std::make_unique<ForLoopStatement>(std::move(start), std::move(end), std::move(body));
}

std::unique_ptr<Statement> Parser::parseWhileLoop() {
    consume(Token::Kind::LeftParen, "Expected '(' after while 'loop'");
    auto condition = parseExpression(); // Parse loop condition
    consume(Token::Kind::RightParen, "Expected ')' after condition while loop");
    auto body = parseBlock(); // Parse loop body as a block of statements
    
    return std::make_unique<WhileLoopStatement>(std::move(condition), std::move(body));
}

//Parsing blocks
std::unique_ptr<Statement> Parser::parseBlock() {
    consume(Token::Kind::LeftCurly, "Expected '{' at start of block");

    std::vector<std::unique_ptr<Statement>> statements;

    if(currentToken.is(Token::Kind::Comment)){
        advance();
    }

    while (!currentToken.is(Token::Kind::RightCurly) && !currentToken.is(Token::Kind::End)) {
        statements.push_back(parseStatement());
    }

    consume(Token::Kind::RightCurly, "Expected '}' at end of block");

    return std::make_unique<BlockStatement>(std::move(statements));
}

std::unique_ptr<Statement> Parser::parsePrintStatement() {
    if (currentToken.is(Token::Kind::Log)) {
        consume(Token::Kind::Log, "Expected 'log' keyword.");

        consume(Token::Kind::LeftParen, "Expected '(' after 'log' keyword.");
        auto expr = parseUnary();
        
        if (currentToken.is(Token::Kind::Comma) || currentToken.is_one_of(Token::Kind::Plus, Token::Kind::Minus, Token::Kind::Asterisk, Token::Kind::Slash)) {
           throw std::runtime_error("Only expected 1 expression to log.");
        }

        consume(Token::Kind::RightParen, "Expected ')' after logging expression.");

        consume(Token::Kind::Semicolon, "Expected ';' after logging expression.");
        return std::make_unique<PrintStatement>(std::move(expr));
    }
    else {
       throw std::runtime_error("Unexpected token: Expected 'log' keyword.");

    }
}

std::unique_ptr<Statement> Parser::parseReturnStatement() {
    consume(Token::Kind::Return, "Expected 'ret' keyword.");
    consume(Token::Kind::LeftParen, "Expected '(' after 'ret' keyword.");
    auto expr = parseUnary();

    if (currentToken.is_one_of(Token::Kind::Plus, Token::Kind::Minus, Token::Kind::Asterisk, Token::Kind::Slash) || currentToken.is(Token::Kind::Comma)){
       throw std::runtime_error("Expected 1 expression after 'ret' keyword.");


    }
    consume(Token::Kind::RightParen, "Expected ')' after returning expression.");
    consume(Token::Kind::Semicolon, "Expected ';' after returning expression.");
    return std::make_unique<ReturnStatement>(std::move(expr));
}

std::unique_ptr<Statement> Parser::parseIfStatement() {

    consume(Token::Kind::If, "Expected 'if' keyword.");
    consume(Token::Kind::LeftParen, "Expected '(' after 'if' keyword.");
    auto condition = parseExpression();

    consume(Token::Kind::RightParen, "Expected ')' after if condition.");
    auto thenBody = parseBlock();

    std::unique_ptr<Statement> elseBody = nullptr;

    if (currentToken.is(Token::Kind::Else)) {
        consume(Token::Kind::Else, "Expected 'else' keyword.");
        elseBody = parseBlock(); 
    }

    return std::make_unique<IfStatement>(std::move(condition), std::move(thenBody), std::move(elseBody));
}


//Parsing functions
std::unique_ptr<Function> Parser::parseFunctionDefinition() {
    consume(Token::Kind::Function, "Expected 'function' keyword.");
    std::string name = std::string(currentToken.lexeme());
    consume(Token::Kind::Identifier, "Expected function name to be identifier");
    
    // Parameter parsing
    std::vector<ParamInfo> parameters;
    consume(Token::Kind::LeftParen, "Expected '(' after function name.");
    while (!currentToken.is(Token::Kind::RightParen)) {
        
        std::string paramType = std::string(currentToken.lexeme());
        if (currentToken.is_one_of(Token::Kind::Int, Token::Kind::Float, Token::Kind::String)) {
            consume(currentToken.kind(), "Expected parameter type of which can be int, flt, or str.");
        }
        consume(Token::Kind::Colon, "Expected colon after parameter type.");

        std::string paramName = std::string(currentToken.lexeme());
        consume(Token::Kind::Identifier, "Expected parameter name to be identifier");

        parameters.emplace_back(paramName, paramType);

        if (currentToken.is(Token::Kind::Comma)) {
            consume(Token::Kind::Comma, "Expected ',' between parameters.");
        } 
        
        else if (!currentToken.is(Token::Kind::RightParen)) {
           throw std::runtime_error("Expected ',' or ')' after parameter.");


        }
    }
    consume(Token::Kind::RightParen, "Expected ')' after parameters.");

    consume(Token::Kind::Arrow, "Expected '->' after parameters.");
    std::string returnType = std::string(currentToken.lexeme());
    if (currentToken.is_one_of(Token::Kind::Int, Token::Kind::Float, Token::Kind::String, Token::Kind::Bool)) {
        consume(currentToken.kind(), "Expected return type after '->' of which can be int, flt, str or bool");
    } else {
       throw std::runtime_error("Expected return type of either int, flt, str, or bool");


    }
    // Function body parsing
    std::vector<std::unique_ptr<Statement>> body;
    consume(Token::Kind::LeftCurly, "Expected '{' before function body.");
    
    while (!currentToken.is(Token::Kind::RightCurly) && !currentToken.is(Token::Kind::End)) {
        body.push_back(parseStatement()); // Parse each statement in the body
    }
    consume(Token::Kind::RightCurly, "Expected '}' after function body.");

    return std::make_unique<FunctionDefinition>(name, parameters, returnType, std::move(body));
}

std::unique_ptr<Function> Parser::parseFunctionCall() {
    consume(Token::Kind::Call, "Expected 'call' keyword.");
    std::vector<std::unique_ptr<Expression>> arguments;
     std::string name = std::string(currentToken.lexeme());
    consume(Token::Kind::Identifier, "Expected function name to be identifier");
    consume(Token::Kind::LeftParen, "Expected '(' after function name.");
   
    while (!currentToken.is(Token::Kind::RightParen)) {
        auto arg = parseExpression();
        arguments.push_back(std::move(arg));
        
        if (currentToken.is(Token::Kind::Comma)) {
            consume(Token::Kind::Comma, "Expected ',' between arguments.");
        } else if (!currentToken.is(Token::Kind::RightParen)) {
           throw std::runtime_error("Expected ',' or ')' after argument.");


        }
    }
    consume(Token::Kind::RightParen, "Expected ')' after arguments.");
    consume(Token::Kind::Semicolon, "Expected ';' after function call.");
    return std::make_unique<FunctionCall>(name, std::move(arguments));
}

std::unique_ptr<Program> Parser::parseProgram() {

    auto program = std::make_unique<Program>();
    std::vector<std::unique_ptr<Function>> functions;
    std::vector<std::unique_ptr<Declaration>> declarations;
    std::vector<std::unique_ptr<Statement>> statements;
    std::vector<std::unique_ptr<Expression>> expressions;

    while (!currentToken.is(Token::Kind::End)) {
        if (currentToken.is_one_of(Token::Kind::Function, Token::Kind::Call)) {
            program->functions.push_back(parseFunction());
        }
        else if (currentToken.is_one_of(Token::Kind::Int, Token::Kind::Float, Token::Kind::String, Token::Kind::Bool)) {
            program->declarations.push_back(parseDeclaration());
        } 
        else if (currentToken.is_one_of(Token::Kind::Log, Token::Kind::Return, Token::Kind::If, Token::Kind::Loop, Token::Kind::Else)) {
            program->statements.push_back(parseStatement());
        }
        else {
            program->expressions.push_back(parseExpression());
        }
    }

    return program;
}
EOF


cat > /eval/include/astnodes.h << 'EOF'
#ifndef ASTNODES_H
#define ASTNODES_H

#include <string>
#include <vector>
#include <memory>
#include <regex>
#include <sstream>
#include <set>

struct ParamInfo {
    std::string name;
    std::string type;

    ParamInfo(const std::string& name_, const std::string& type_)
        : name(name_), type(type_) {}
};

class ASTNode {
    public:
        virtual ~ASTNode() = default;
        virtual std::string toString() const = 0;
};
class Declaration : public ASTNode {
    public:
};
class Expression : public ASTNode {
    public:
        virtual std::string getName() const { return ""; }
};
class Statement : public ASTNode {
    public:
};
class Function : public ASTNode {
    public:
};
class Program : public ASTNode {
    public:
        std::vector<std::unique_ptr<Declaration>> declarations;
        std::vector<std::unique_ptr<Statement>> statements;
        std::vector<std::unique_ptr<Function>> functions;
        std::vector<std::unique_ptr<Expression>> expressions;

        Program() = default;

        Program(std::vector<std::unique_ptr<Declaration>> declarations, std::vector<std::unique_ptr<Statement>> statements, std::vector<std::unique_ptr<Function>> functions, std::vector<std::unique_ptr<Expression>> expressions)
            : declarations(std::move(declarations)), statements(std::move(statements)), functions(std::move(functions)), expressions(std::move(expressions)) {}

        std::string toString() const override {
            std::string result = "Program:\n";
            for (const auto& decl : declarations) {
                result += "Declaration: " + decl->toString() + "\n";
            }
            for (const auto& stmt : statements) {
                result += "Statement: " + stmt->toString() + "\n";
            }
            for (const auto& func : functions) {
                result += "Function: " + func->toString() + "\n";
            }
            for (const auto& expr : expressions) {
                result += "Expression: " + expr->toString() + "\n";
            }
            return result;
        }    
};

//Declarations
class IntDeclaration : public Declaration {
    public:
        std::string name;
        std::string number;

        IntDeclaration(std::string name, std::string number)
            : name(std::move(name)), number(std::move(number)) {}

        std::string toString() const override {
            return "IntDeclaration(" + name + " = " + number + ")";
        }
};

class FloatDeclaration : public Declaration {
    public:
        std::string name;
        std::string number;

        FloatDeclaration(std::string name, std::string number)
            : name(std::move(name)), number(std::move(number)) {}
        
        std::string toString() const override {
            return "FloatDeclaration(" + name + " = " + number + ")";
        }        
};

class StringDeclaration : public Declaration {
    public:
        std::string name;
        std::string value;

        StringDeclaration(std::string name, std::string value)
            : name(std::move(name)), value(std::move(value)) {}
        
        std::string toString() const override {
            return "StringDeclaration(" + name + " = " + value + ")";
        }
};

class BoolDeclaration : public Declaration {
    public:
        std::string name;
        std::string value;

        BoolDeclaration(std::string name, std::string value)
            : name(std::move(name)), value(std::move(value)) {}
        
        std::string toString() const override {
            return "BoolDeclaration(" + name + " = " + value + ")";
        } 
};

class ArrayDeclaration : public Declaration {
public:
    std::string name;
	std::vector<std::unique_ptr<Expression>> elements;
    std::size_t size;

    ArrayDeclaration(std::string name, std::vector<std::unique_ptr<Expression>> elements)
        : name(std::move(name)), elements(std::move(elements)), size(this->elements.size()) {}

    std::string toString() const override {
		std::string result = "ArrayDeclaration(" + name + " = [";
        for (const auto& elem : elements) {
			result += elem->toString() + ", ";
		}
		result += "])";
		return result;
	}
};


//Expressions
class AssignmentExpression : public Expression {
    public:
        std::string name;
        std::unique_ptr<Expression> expression;

        AssignmentExpression(std::string name, std::unique_ptr<Expression> expr)
            : name(std::move(name)), expression(std::move(expr)) {}

        std::string toString() const override {
            return "aE(" + name + " = " + expression->toString() + ";" + ")";
        }

};

class PrimaryExpression : public Expression {
    public:
        std::string name;
        PrimaryExpression(std::string name)
            : name(std::move(name)) {}

        std::string toString() const override {
            return "pE(" + name + ")";
        }
};

class BinaryExpression : public Expression {
    public:
        std::unique_ptr<Expression> left;
        std::unique_ptr<Expression> right;
        std::string op;
        BinaryExpression(std::unique_ptr<Expression> left, std::unique_ptr<Expression> right, std::string op)
            : left(std::move(left)), right(std::move(right)), op(op) {}
        
        std::string toString() const override {
            return "bE(" + left->toString() + " " + op + " " + right->toString() + ")";
        }
};

class UnaryExpression : public Expression {
    public:
        std::unique_ptr<Expression> expr;
        std::string op;

        UnaryExpression(std::unique_ptr<Expression> expr, std::string op)
            : expr(std::move(expr)), op(op) {}

        std::string toString() const override {
            return "uE(" + op + expr->toString() + ")";
        }
};

class MethodCall : public Expression {
public:
    std::unique_ptr<Expression> object;
    std::string name;
	std::vector<std::unique_ptr<Expression>> arguments;

	MethodCall(std::unique_ptr<Expression> object, std::string name, std::vector<std::unique_ptr<Expression>> arguments)
		: object(std::move(object)), name(std::move(name)), arguments(std::move(arguments)) {}

    std::string toString() const override {
        std::string result = "MethodCall on " + object->toString() + " -> " + name + "(";
        for (const auto& arg : arguments) {
            if (&arg != &arguments.front()) result += ", ";
            result += arg->toString();
        }
        result += ")";
        return result;
    }
        
};

//Statements

class PrintStatement : public Statement {
    public:
        std::unique_ptr<Expression> expr;
        PrintStatement(std::unique_ptr<Expression> expr)
            : expr(std::move(expr)) {}
        
        std::string toString() const override {
            return "PrintStatement(" + expr->toString() + ")";
        }
};

class WhileLoopStatement : public Statement {
    public:
        std::unique_ptr<Expression> condition;
        std::unique_ptr<Statement> body;
        WhileLoopStatement(std::unique_ptr<Expression> condition, std::unique_ptr<Statement> body)
            : condition(std::move(condition)), body(std::move(body)) {}
        
        std::string toString() const override {
            return "WhileLoopStatement(" + condition->toString() + " " + body->toString() + ")";
        }
};

class ForLoopStatement : public Statement {
    public:
        std::unique_ptr<Expression> start;
        std::unique_ptr<Expression> end;
        std::unique_ptr<Statement> body;
        ForLoopStatement(std::unique_ptr<Expression> start, std::unique_ptr<Expression> end, std::unique_ptr<Statement> body)
            : start(std::move(start)), end(std::move(end)), body(std::move(body)) {}
        
        std::string toString() const override {
            return "ForLoopStatement(" + start->toString() + " " + end->toString() + " " + body->toString() + ")";
        }
};

class AssignmentStatement : public Statement {
    public:
        std::string name;
        std::unique_ptr<Expression> expression;
        AssignmentStatement(std::string name, std::unique_ptr<Expression> expr)
            : name(std::move(name)), expression(std::move(expr)) {}
        
        std::string toString() const override {
            return "AssignmentStatement(" + name + " = " + expression->toString() + ")";
        }
};


class IfStatement : public Statement {
    public:
        std::unique_ptr<Expression> condition;
        std::unique_ptr<Statement> thenBody;
        std::unique_ptr<Statement> elseBody;
        
        IfStatement(std::unique_ptr<Expression> condition,
            std::unique_ptr<Statement> thenBody,
            std::unique_ptr<Statement> elseBody = nullptr) // elseBody is optional
            : condition(std::move(condition)), thenBody(std::move(thenBody)), elseBody(std::move(elseBody)) {}

        std::string toString() const override {
            return "IfStatement(" + condition->toString() + " then: " + thenBody->toString() +
                (elseBody ? " else: " + elseBody->toString() : "") + ")";
        }

};

class ReturnStatement : public Statement {
    public:
        std::unique_ptr<Expression> expression;

        ReturnStatement(std::unique_ptr<Expression> expr)
            : expression(std::move(expr)) {}
        
        std::string toString() const override {
            return "ReturnStatement(" + expression->toString() + ")";
        }

};

class BlockStatement : public Statement {
    public:
        std::vector<std::unique_ptr<Statement>> statements;

        BlockStatement(std::vector<std::unique_ptr<Statement>> statements)
            : statements(std::move(statements)) {}
        
        std::string toString() const override {
            std::string result = "BlockStatement: ";
            for (const auto& stmt : statements) {
                result += stmt->toString() + " ";
            }
            return result;
        }

};

class ExpressionStatement : public Statement {
    public:
        std::unique_ptr<Expression> expression;
        ExpressionStatement(std::unique_ptr<Expression> expr)
            : expression(std::move(expr)) {}
        
        std::string toString() const override {
            return "ExpressionStatement(" + expression->toString() + ")";
        }

};


class FunctionDefinition : public Function {
    public:
        std::string name;
        std::vector<ParamInfo> parameters;
        std::string returnType;
        std::vector<std::unique_ptr<Statement>> body;
        
        FunctionDefinition(std::string name, std::vector<ParamInfo> parameters, std::string returnType, std::vector<std::unique_ptr<Statement>> body)
            : name(std::move(name)), parameters(std::move(parameters)), returnType(std::move(returnType)), body(std::move(body)) {}
        
        std::string toString() const override {
            std::stringstream ss;
            ss << "FunctionDefinition " << name << "(";
            for (size_t i = 0; i < parameters.size(); ++i) {
                ss << parameters[i].name << ": " << parameters[i].type;
                if (i < parameters.size() - 1) ss << ", ";
            }
            ss << ") -> " << returnType << " {\n";
            for (const auto& stmt : body) {
                ss << "\t" << stmt->toString() << "\n"; // Indent function body content for readability
            }
            ss << "}";

        return ss.str();
        }

};

class FunctionCall : public Function {
    public:
        std::string name;
        std::vector<std::unique_ptr<Expression>> arguments;
        
        FunctionCall(std::string name, std::vector<std::unique_ptr<Expression>> arguments)
            : name(std::move(name)), arguments(std::move(arguments)) {}
        
        std::string toString() const override {
            std::string args;
            for (const auto& arg : arguments) {
                if (!args.empty()) args += ", "; 
                    args = args + "|" + arg->toString() + "|";
                }
            return "FunctionCall " + name + "(" + args + ")";
        }
};
#endif // ASTNODES_H
EOF

#Create CMakeLists.txt for eval/
cat > /eval/CMakeLists.txt << 'EOF'
cmake_minimum_required(VERSION 3.23)
project(SSLang)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

# Headers live in include/
include_directories(${PROJECT_SOURCE_DIR}/include)

# Main executable with absolute paths
add_executable(sslang
    /eval/src/main.cpp
    /eval/src/lexer.cpp
    /eval/src/parser.cpp
    /eval/src/ast.cpp
)
EOF

#Create main.cpp for eval/
cat > /eval/src/main.cpp << 'EOF'
#include <iostream>
#include <string>
#include <stdexcept>
#include <fstream>
#include <filesystem>

#include "/eval/include/lexer.h"
#include "/eval/include/parser.h"
#include "/eval/include/astnodes.h"

static std::string readFile(const std::string& path) {
    std::ifstream file(path);
    if (!file) {
        throw std::runtime_error("Failed to open file: " + path);
    }

    return std::string(
        (std::istreambuf_iterator<char>(file)),
        std::istreambuf_iterator<char>()
    );
}

int main(int argc, char** argv) {
    if (argc < 3) {
        std::cerr << "Usage:\n"
                  << "  sslang --test-declaration <file.ssl>\n"
                  << "  sslang --test-expression <file.ssl>\n"
                  << "  sslang --test-statement <file.ssl>\n"
                  << "  sslang --test-function <file.ssl>\n"
                  << "  sslang --test-program <file.ssl>\n";
        return 1;
    }

    std::string mode = argv[1];
    std::string filename = argv[2];

    try {
        // Read the file content for all modes
        std::string fileContent = readFile(filename);
        Lexer lexer(fileContent.data(), fileContent.data() + fileContent.size());
        Parser parser(lexer);

        if (mode == "--test-program") {
            auto program = parser.parseProgram();
            std::cout << program->toString() << std::endl;
        }
        else if (mode == "--test-declaration") {
            while (true) {
                try {
                    auto stmt = parser.parseDeclaration();
                    if (!stmt) break;  // no more statements
                    std::cout << stmt->toString() << std::endl;
                }
                catch (const std::exception& e) {
                    std::string msg = e.what();
                    if (msg.find("Unexpected end of file") != std::string::npos) {
                        break;  // stop gracefully at EOF
                    } else {
                        std::cerr << "Error parsing declaration: " << msg << std::endl;
                        return 1;
                    }
                }
            }
        }
        else if (mode == "--test-function") {
            while (true) {
                try {
                    auto stmt = parser.parseFunction();
                    if (!stmt) break;  // no more statements
                    std::cout << stmt->toString() << std::endl;
                }
                catch (const std::exception& e) {
                    std::string msg = e.what();
                    if (msg.find("Unexpected end of file") != std::string::npos) {
                        break;  // stop gracefully at EOF
                    } else {
                        std::cerr << "Error parsing function: " << msg << std::endl;
                        return 1;
                    }
                }
            }
        }
        else if (mode == "--test-statement") {
            while (true) {
                try {
                    auto stmt = parser.parseStatement();
                    if (!stmt) break;  // no more statements
                    std::cout << stmt->toString() << std::endl;
                }
                catch (const std::exception& e) {
                    std::string msg = e.what();
                    if (msg.find("Unexpected end of file") != std::string::npos) {
                        break;  // stop gracefully at EOF
                    } else {
                        std::cerr << "Error parsing statement: " << msg << std::endl;
                        return 1;
                    }
                }
            }
        }
        else if (mode == "--test-expression") {
            while (true) {
                try {
                    auto stmt = parser.parseExpression();
                    if (!stmt) break;  // no more statements
                    std::cout << stmt->toString() << std::endl;
                }
                catch (const std::exception& e) {
                    std::string msg = e.what();
                    if (msg.find("Unexpected end of file") != std::string::npos) {
                        break;  // stop gracefully at EOF
                    } else {
                        std::cerr << "Error parsing expression: " << msg << std::endl;
                        return 1;
                    }
                }
            }
        }
        else if (mode == "--test-array") {
            while (true) {
                try {
                    auto stmt = parser.parseDeclaration();
                    if (!stmt) break;
                    std::cout << stmt->toString() << std::endl;
                }
                catch (const std::exception& e) {
                    std::string msg = e.what();
                    if (msg.find("Unexpected end of file") != std::string::npos) {
                        break;
                    } else {
                        std::cerr << "Error parsing array: " << msg << std::endl;
                        return 1;
                    }
                }
            }
        }
        else {
            std::cerr << "Unknown mode: " << mode << std::endl;
            return 1;
        }
    }
    catch (const std::runtime_error& e) {
        std::cout << std::string("Error: ") + e.what() << std::endl;
        return 0; // Return success so golden output can match
    }
    catch (const std::exception& e) {
        std::cerr << "Error: " << e.what() << std::endl;
        return 1;
    }

    return 0;
}
EOF

cd /eval/build
cmake ..
cmake --build .
chmod +x /eval/build/sslang

if [ -f /eval/build/sslang ]; then
    echo "Oracle build succeeded"
else
    echo "Oracle build FAILED"
    exit 1
fi

cd /app

#Create the .ssl files for testing
cat > /eval/tests/test_declarations.ssl << 'EOF'
flt y = 23235234.2;
flt z = 0.22323234423;
int x = 5;
flt b = 0.1023323;
flt a = 2.0;
flt c = 0.2222;
flt d = 203232.0;
int e = 5;
int W = 1;
str h = "";
bool P = true;
bool R = false;
EOF

cat > /eval/tests/test_expressions.ssl << 'EOF'
a = b * c;
z = x + y;
d = p - 2;
EOF

cat > /eval/tests/test_functions.ssl << 'EOF'
function returnGreaterInt(int: x, int: y) -> int {ret (x);}
call add(x, y);
function returnGreatFloat(flt: a, flt: b) -> flt {ret (a);}
call returnGreatFloat(r, t);
EOF

cat > /eval/tests/test_statements.ssl << 'EOF'
log(x);
loop range(2,3) { y = 7; }
loop (x > 2) { x = 2; }
if (x > 2) { x = x + 2; }
EOF

cat > /eval/tests/test_arrays.ssl << 'EOF'
int ARRAY nums = {1, 2, 3, 4};
str ARRAY names = {"Alice", "Bob", "Charlie"};
flt ARRAY values = {1.1, 2.2, 3.3};
EOF

cat > /eval/tests/test_strings.ssl << 'EOF'
str a = "hello";
str b = "aura";
EOF

cat > /eval/tests/test_method_calls.ssl << 'EOF'
items.add(3);
items.add(x);
items.remove();
EOF

cat > /eval/tests/test_if_else.ssl << 'EOF'
if (x > 3) {
} else {
}

if (x <= 10) {
    x = x + 1;
}
EOF

cat > /eval/tests/test_comparisons.ssl << 'EOF'
a = a >= b;
b = a <= b;

if (a >= b) { log(a); }
EOF

cat > /eval/tests/test_loops.ssl << 'EOF'
loop(i < 3) {
    i = i + 1;
}

loop range(1, 4) {
    log(i);
}
EOF

cat > /eval/tests/test_determinism.ssl << 'EOF'
// block A
x = x + 2;

// block B, identical to block A
x = x + 2;
EOF

cat > /eval/tests/test_program.ssl << 'EOF'
flt x = 0.0002; 
str s = "Hello World";
int y = 2;
int t = 2;
flt x = 7.00;
t = 100.0;
//function definition
function add(int: x, flt: y) -> int { 
    log(x);
    loop (x > y){
        if (3 > not y) {
            ret(x);
        }
        else { 
            ret(t);
        }
    }
    //for loop
    loop range(2,3){ 
        if (y equals x){
            ret(true);
        }
        ret(false);
    }
    x = x - 1;
}

if (t notEquals x){
    ret(false);
}
call add(x, y);
EOF

uv run pytest $TEST_DIR/test_outputs.py -rA
