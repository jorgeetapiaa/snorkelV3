package protocol

import "fmt"

type Value struct {
	Type   byte
	Str    string
	Num    int64
	Array  []Value
	IsNull bool
}

func SimpleString(s string) Value {
	return Value{Type: TypeSimpleString, Str: s}
}

func ErrorVal(msg string) Value {
	return Value{Type: TypeError, Str: msg}
}

func IntegerVal(n int64) Value {
	return Value{Type: TypeInteger, Num: n}
}

func BulkString(s string) Value {
	return Value{Type: TypeBulkString, Str: s}
}

func NullBulk() Value {
	return Value{Type: TypeBulkString, IsNull: true}
}

func ArrayVal(elems []Value) Value {
	return Value{Type: TypeArray, Array: elems}
}

func NullArray() Value {
	return Value{Type: TypeArray, IsNull: true}
}

func (v Value) String() string {
	switch v.Type {
	case TypeSimpleString:
		return fmt.Sprintf("+%s", v.Str)
	case TypeError:
		return fmt.Sprintf("-%s", v.Str)
	case TypeInteger:
		return fmt.Sprintf(":%d", v.Num)
	case TypeBulkString:
		if v.IsNull {
			return "(nil)"
		}
		return fmt.Sprintf("%q", v.Str)
	case TypeArray:
		if v.IsNull {
			return "(nil)"
		}
		return fmt.Sprintf("(%d elements)", len(v.Array))
	}
	return "(unknown)"
}
