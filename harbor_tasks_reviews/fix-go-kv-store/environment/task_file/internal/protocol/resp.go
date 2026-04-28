package protocol

import (
	"bufio"
	"fmt"
	"io"
	"strconv"
	"strings"
)

type Reader struct {
	rd *bufio.Reader
}

func NewReader(r io.Reader) *Reader {
	return &Reader{rd: bufio.NewReaderSize(r, 4096)}
}

func (r *Reader) readLine() (string, error) {
	line, err := r.rd.ReadString('\n')
	if err != nil {
		return "", err
	}
	return strings.TrimRight(line, "\r\n"), nil
}

func (r *Reader) ReadValue() (Value, error) {
	line, err := r.readLine()
	if err != nil {
		return Value{}, err
	}
	if len(line) == 0 {
		return Value{}, fmt.Errorf("empty line")
	}

	switch line[0] {
	case TypeSimpleString:
		return SimpleString(line[1:]), nil
	case TypeError:
		return ErrorVal(line[1:]), nil
	case TypeInteger:
		n, err := strconv.ParseInt(line[1:], 10, 64)
		if err != nil {
			return Value{}, fmt.Errorf("invalid integer: %s", line)
		}
		return IntegerVal(n), nil
	case TypeBulkString:
		return r.readBulkString(line)
	case TypeArray:
		return r.readArray(line)
	default:
		return r.readInline(line)
	}
}

func (r *Reader) readBulkString(header string) (Value, error) {
	length, err := strconv.Atoi(header[1:])
	if err != nil {
		return Value{}, fmt.Errorf("invalid bulk length: %s", header)
	}
	if length == -1 {
		return NullBulk(), nil
	}

	buf := make([]byte, length+1)
	_, err = io.ReadFull(r.rd, buf)
	if err != nil {
		return Value{}, err
	}
	return BulkString(string(buf[:length])), nil
}

func (r *Reader) readArray(header string) (Value, error) {
	count, err := strconv.Atoi(header[1:])
	if err != nil {
		return Value{}, fmt.Errorf("invalid array length: %s", header)
	}
	if count == -1 {
		return NullArray(), nil
	}

	elems := make([]Value, count)
	for i := 0; i < count; i++ {
		val, err := r.ReadValue()
		if err != nil {
			return Value{}, fmt.Errorf("error reading array element %d: %w", i, err)
		}
		elems[i] = val
	}
	return ArrayVal(elems), nil
}

func (r *Reader) readInline(line string) (Value, error) {
	parts := strings.Fields(line)
	if len(parts) == 0 {
		return Value{}, fmt.Errorf("empty command")
	}
	elems := make([]Value, len(parts))
	for i, p := range parts {
		elems[i] = BulkString(p)
	}
	return ArrayVal(elems), nil
}

// Writer serializes RESP values to a buffered writer.
type Writer struct {
	wr *bufio.Writer
}

func NewWriter(w io.Writer) *Writer {
	return &Writer{wr: bufio.NewWriter(w)}
}

func (w *Writer) WriteValue(v Value) error {
	switch v.Type {
	case TypeSimpleString:
		w.wr.WriteByte(TypeSimpleString)
		w.wr.WriteString(v.Str)
		w.wr.WriteString(CRLF)
	case TypeError:
		w.wr.WriteByte(TypeError)
		w.wr.WriteString(v.Str)
		w.wr.WriteString(CRLF)
	case TypeInteger:
		w.wr.WriteByte(TypeInteger)
		w.wr.WriteString(strconv.FormatInt(v.Num, 10))
		w.wr.WriteString(CRLF)
	case TypeBulkString:
		if v.IsNull {
			w.wr.WriteString("$-1")
			w.wr.WriteString(CRLF)
		} else {
			w.wr.WriteByte(TypeBulkString)
			w.wr.WriteString(strconv.Itoa(len(v.Str)))
			w.wr.WriteString(CRLF)
			w.wr.WriteString(v.Str)
			w.wr.WriteString(CRLF)
		}
	case TypeArray:
		if v.IsNull {
			w.wr.WriteString("*-1")
			w.wr.WriteString(CRLF)
		} else {
			w.wr.WriteByte(TypeArray)
			w.wr.WriteString(strconv.Itoa(len(v.Array)))
			w.wr.WriteString(CRLF)
			for _, elem := range v.Array {
				if err := w.WriteValue(elem); err != nil {
					return err
				}
			}
		}
	default:
		return fmt.Errorf("unknown RESP type: %c", v.Type)
	}
	return nil
}

func (w *Writer) Flush() error {
	return w.wr.Flush()
}
