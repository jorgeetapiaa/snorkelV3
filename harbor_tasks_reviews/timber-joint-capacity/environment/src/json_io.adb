with Ada.Text_IO;
with Ada.Strings.Fixed;
with Ada.Characters.Latin_1;

package body JSON_IO is

   LF : constant Character := Ada.Characters.Latin_1.LF;

   function Trim (S : String) return String is
   begin
      return Ada.Strings.Fixed.Trim (S, Ada.Strings.Both);
   end Trim;

   function Strip_Quotes (S : String) return String is
   begin
      if S'Length >= 2 and then S (S'First) = '"' and then S (S'Last) = '"' then
         return S (S'First + 1 .. S'Last - 1);
      end if;
      return S;
   end Strip_Quotes;

   function Find_Value (Source : JSON_String; Key : String) return String is
      S       : constant String := To_String (Source);
      Pattern : constant String := """" & Key & """";
      Pos     : Natural;
      Colon   : Natural;
      Start   : Natural;
      Finish  : Natural;
      Depth   : Natural := 0;
   begin
      Pos := Ada.Strings.Fixed.Index (S, Pattern);
      if Pos = 0 then
         return "";
      end if;
      Colon := Ada.Strings.Fixed.Index (S (Pos + Pattern'Length .. S'Last), ":");
      if Colon = 0 then
         return "";
      end if;
      Start := Colon + 1;
      while Start <= S'Last and then (S (Start) = ' ' or else S (Start) = LF
        or else S (Start) = ASCII.HT) loop
         Start := Start + 1;
      end loop;
      if Start > S'Last then
         return "";
      end if;
      if S (Start) = '"' then
         Finish := Ada.Strings.Fixed.Index (S (Start + 1 .. S'Last), """");
         if Finish = 0 then
            return "";
         end if;
         return S (Start .. Finish);
      end if;
      Finish := Start;
      while Finish <= S'Last loop
         exit when S (Finish) = ',' or else S (Finish) = '}' or else S (Finish) = ']'
           or else S (Finish) = LF;
         if S (Finish) = '{' or else S (Finish) = '[' then
            Depth := Depth + 1;
         elsif S (Finish) = '}' or else S (Finish) = ']' then
            if Depth = 0 then
               exit;
            end if;
            Depth := Depth - 1;
         end if;
         Finish := Finish + 1;
      end loop;
      return Trim (S (Start .. Finish - 1));
   end Find_Value;

   function Get_String (Source : JSON_String; Key : String) return String is
   begin
      return Strip_Quotes (Find_Value (Source, Key));
   end Get_String;

   function Get_Float (Source : JSON_String; Key : String) return Long_Float is
      V : constant String := Find_Value (Source, Key);
   begin
      return Long_Float'Value (V);
   end Get_Float;

   function Get_Integer (Source : JSON_String; Key : String) return Integer is
      V : constant String := Find_Value (Source, Key);
   begin
      return Integer'Value (V);
   end Get_Integer;

   function Read_File (Path : String) return JSON_String is
      File   : Ada.Text_IO.File_Type;
      Result : Unbounded_String;
      Line   : String (1 .. 4096);
      Last   : Natural;
   begin
      Ada.Text_IO.Open (File, Ada.Text_IO.In_File, Path);
      while not Ada.Text_IO.End_Of_File (File) loop
         Ada.Text_IO.Get_Line (File, Line, Last);
         Append (Result, Line (1 .. Last));
         Append (Result, LF);
      end loop;
      Ada.Text_IO.Close (File);
      return Result;
   end Read_File;

   function Create return JSON_Builder is
   begin
      return (Buffer => Null_Unbounded_String, Count => 0);
   end Create;

   procedure Add (Self : in out JSON_Builder; Key : String; Value : String) is
   begin
      if Self.Count > 0 then
         Append (Self.Buffer, ", ");
      end if;
      Append (Self.Buffer, """" & Key & """: """ & Value & """");
      Self.Count := Self.Count + 1;
   end Add;

   procedure Add (Self : in out JSON_Builder; Key : String; Value : Long_Float) is
      Img : constant String := Trim (Long_Float'Image (Value));
   begin
      if Self.Count > 0 then
         Append (Self.Buffer, ", ");
      end if;
      Append (Self.Buffer, """" & Key & """: " & Img);
      Self.Count := Self.Count + 1;
   end Add;

   procedure Add (Self : in out JSON_Builder; Key : String; Value : Integer) is
      Img : constant String := Trim (Integer'Image (Value));
   begin
      if Self.Count > 0 then
         Append (Self.Buffer, ", ");
      end if;
      Append (Self.Buffer, """" & Key & """: " & Img);
      Self.Count := Self.Count + 1;
   end Add;

   procedure Add_Bool (Self : in out JSON_Builder; Key : String; Value : Boolean) is
   begin
      if Self.Count > 0 then
         Append (Self.Buffer, ", ");
      end if;
      if Value then
         Append (Self.Buffer, """" & Key & """: true");
      else
         Append (Self.Buffer, """" & Key & """: false");
      end if;
      Self.Count := Self.Count + 1;
   end Add_Bool;

   function To_String (Self : JSON_Builder) return String is
   begin
      return "{" & Ada.Strings.Unbounded.To_String (Self.Buffer) & "}";
   end To_String;

   function Create_Array return JSON_Array_Builder is
   begin
      return (Buffer => Null_Unbounded_String, Count => 0);
   end Create_Array;

   procedure Append (Self : in out JSON_Array_Builder; Value : String) is
   begin
      if Self.Count > 0 then
         Ada.Strings.Unbounded.Append (Self.Buffer, ", ");
      end if;
      Ada.Strings.Unbounded.Append (Self.Buffer, Value);
      Self.Count := Self.Count + 1;
   end Append;

   function To_String (Self : JSON_Array_Builder) return String is
   begin
      return "[" & Ada.Strings.Unbounded.To_String (Self.Buffer) & "]";
   end To_String;

end JSON_IO;
