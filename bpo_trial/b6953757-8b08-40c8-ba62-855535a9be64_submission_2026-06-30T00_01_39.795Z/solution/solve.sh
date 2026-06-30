#!/usr/bin/env bash
# solve.sh -- reference solution for ruby-stomp-parser-51c3
# writes the correct Ruby implementation to /app/parser.rb
set -euo pipefail

cat > /app/parser.rb << 'RUBY'
#!/usr/bin/env ruby
# parser.rb -- STOMP 1.2 frame parser
#
# usage: ruby /app/parser.rb < input_frames
# spec:  /app/stomp_spec.md

require 'json'
require 'base64'

raw = $stdin.binmode.read

if raw.empty?
  puts "[]"
  exit 0
end

def unescape_value(v)
  result = []
  i = 0
  while i < v.length
    ch = v[i]
    if ch == "\\"
      if i + 1 >= v.length
        raise "invalid escape in header value"
      end
      nxt = v[i + 1]
      case nxt
      when "r"  then result << "\r"
      when "n"  then result << "\n"
      when "c"  then result << ":"
      when "\\" then result << "\\"
      else
        raise "invalid escape in header value"
      end
      i += 2
    else
      result << ch
      i += 1
    end
  end
  result.join
end

frames = []
pos = 0
n = raw.bytesize

begin
  while pos < n
    # Skip heartbeat lines (lone LF bytes between frames)
    while pos < n && raw.getbyte(pos) == 0x0A
      pos += 1
    end
    break if pos >= n

    # Read command line up to LF
    nl = raw.index("\n", pos)
    if nl.nil?
      # no newline -- truncated, check for content
      remainder = raw.byteslice(pos, n - pos)
      raise "missing header separator" if remainder && remainder.bytesize > 0
      break
    end

    cmd_bytes = raw.byteslice(pos, nl - pos)
    pos = nl + 1

    # Reject CR in command
    if cmd_bytes.include?("\r")
      raise "empty command"
    end

    command = cmd_bytes.dup.force_encoding("BINARY").encode("UTF-8", invalid: :replace, undef: :replace)

    raise "empty command" if command.empty?

    # Read headers
    headers = {}
    keys_seen = {}

    loop do
      raise "missing header separator" if pos >= n

      nl2 = raw.index("\n", pos)
      raise "missing header separator" if nl2.nil?

      line_bytes = raw.byteslice(pos, nl2 - pos)
      pos = nl2 + 1

      # Strip trailing CR
      if line_bytes.bytesize > 0 && line_bytes.getbyte(line_bytes.bytesize - 1) == 0x0D
        line_bytes = line_bytes.byteslice(0, line_bytes.bytesize - 1)
      end

      # Blank line = end of headers
      break if line_bytes.empty?

      line = line_bytes.force_encoding("BINARY").encode("UTF-8", invalid: :replace, undef: :replace)

      colon_pos = line.index(":")
      raise "invalid header line" if colon_pos.nil?

      key = line[0, colon_pos]
      raw_val = line[colon_pos + 1..]

      unescaped = unescape_value(raw_val)

      # First occurrence wins
      unless keys_seen.key?(key)
        headers[key] = unescaped
        keys_seen[key] = true
      end
    end

    # Extract body
    if headers.key?("content-length")
      cl_str = headers["content-length"]
      # Must be non-negative decimal integer, no leading zeros except "0"
      raise "invalid content-length value" unless cl_str.match?(/\A\d+\z/)
      raise "invalid content-length value" if cl_str.length > 1 && cl_str[0] == "0"
      cl = cl_str.to_i

      body = raw.byteslice(pos, cl)
      raise "truncated body" if body.nil? || body.bytesize < cl
      pos += cl

      # Must be followed by NULL
      raise "missing NULL terminator after content-length body" if pos >= n || raw.getbyte(pos) != 0x00
      pos += 1
    else
      null_pos = raw.index("\x00", pos)
      raise "truncated body" if null_pos.nil?
      body = raw.byteslice(pos, null_pos - pos)
      pos = null_pos + 1
    end

    body_b64 = Base64.strict_encode64(body)
    frames << { "command" => command, "headers" => headers, "body_b64" => body_b64 }
  end

rescue => e
  puts JSON.generate({ "error" => e.message })
  exit 1
end

puts JSON.generate(frames)
exit 0
RUBY
