import sys
import json
import re


def tokenize(text):
    text = text.replace('\ufeff', '')
    text = re.sub(r'\|\|.*', '', text)

    token_spec = [
        ('NUMBER', r'[+-]?(?:[1-9][0-9]*|0)'),
        ('STRING', r'@"[^"]*"'),
        ('CONST_DEF', r'<-'),
        ('CONST_USE', r'\$\([a-zA-Z][a-zA-Z0-9_]*\)'),
        ('NAME', r'[a-zA-Z][a-zA-Z0-9_]*'),
        ('SYMBOL', r'[\[\]\{\}=,]'),
        ('SKIP', r'[ \t\n\r]+'),
        ('MISMATCH', r'.'),
    ]
    tok_regex = '|'.join('(?P<%s>%s)' % pair for pair in token_spec)

    tokens = []
    for mo in re.finditer(tok_regex, text):
        kind = mo.lastgroup
        value = mo.group()
        if kind == 'SKIP':
            continue
        elif kind == 'MISMATCH':
            raise SyntaxError(f"Синтаксическая ошибка: "
                              f"недопустимый символ '{value}'")
        tokens.append((kind, value))
    return tokens


class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0
        self.constants = {}

    def peek(self):
        return self.tokens[self.pos] \
            if self.pos < len(self.tokens) else ('EOF', '')

    def consume(self, expected_kind=None, expected_value=None):
        kind, value = self.peek()
        if expected_kind and kind != expected_kind:
            raise SyntaxError(f"Ожидалось {expected_kind}, "
                              f"получено {kind} ('{value}')")
        if expected_value and value != expected_value:
            raise SyntaxError(f"Ожидалось '{expected_value}', "
                              f"получено '{value}'")
        self.pos += 1
        return value

    def parse_value(self):
        kind, value = self.peek()

        if kind == 'NUMBER':
            self.consume('NUMBER')
            return int(value)

        elif kind == 'STRING':
            self.consume('STRING')
            return value[2:-1]

        elif kind == 'CONST_USE':
            self.consume('CONST_USE')
            name = value[2:-1]
            if name not in self.constants:
                raise SyntaxError(f"Неизвестная константа: "
                                  f"{name}")
            return self.constants[name]

        elif value == '[':
            self.consume('SYMBOL', '[')
            arr = []
            while self.peek()[1] != ']':
                if self.peek()[1] == ',':
                    self.consume('SYMBOL', ',')
                    continue
                arr.append(self.parse_value())
            self.consume('SYMBOL', ']')
            return arr

        elif value == 'struct':
            self.consume('NAME', 'struct')
            self.consume('SYMBOL', '{')
            dct = {}
            while self.peek()[1] != '}':
                if self.peek()[1] == ',':
                    self.consume('SYMBOL', ',')
                    continue
                key = self.consume('NAME')
                self.consume('SYMBOL', '=')
                val = self.parse_value()
                dct[key] = val
                if self.peek()[1] == ',':
                    self.consume('SYMBOL', ',')
            self.consume('SYMBOL', '}')
            return dct

        else:
            raise SyntaxError(f"Неожиданный токен: {value}")

    def parse(self):
        result = {}
        while self.pos < len(self.tokens):
            kind, value = self.peek()

            if kind == 'NAME' and \
                    self.pos + 1 < len(self.tokens) \
                    and self.tokens[self.pos + 1][1] == '<-':
                name = self.consume('NAME')
                self.consume('CONST_DEF')
                val = self.parse_value()
                self.constants[name] = val

            elif value == '{':
                self.consume('SYMBOL', '{')
                while self.peek()[1] != '}':
                    if self.peek()[1] == ',':
                        self.consume('SYMBOL', ',')
                        continue
                    key = self.consume('NAME')
                    self.consume('SYMBOL', '=')
                    val = self.parse_value()
                    result[key] = val
                    if self.peek()[1] == ',':
                        self.consume('SYMBOL', ',')
                self.consume('SYMBOL', '}')
            else:
                raise SyntaxError(f"Ожидалось объявление "
                                  f"константы или структура, "
                                  f"получено: {value}")
        return result


def main():
    if len(sys.argv) != 3:
        print("Использование: python translator.py "
              "<входной_файл> <выходной_файл.json>")
        sys.exit(1)

    input_file = sys.argv[1]
    output_file = sys.argv[2]

    try:
        with open(input_file, 'r', encoding='utf-8') as f:
            text = f.read()

        tokens = tokenize(text)
        parser = Parser(tokens)
        json_data = parser.parse()

        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(json_data, f, indent=4, ensure_ascii=False)

        print(f"Трансляция успешна. "
              f"Результат записан в {output_file}")

    except Exception as e:
        print(f"Ошибка трансляции: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()