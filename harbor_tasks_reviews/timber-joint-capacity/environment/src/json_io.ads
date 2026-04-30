with Ada.Strings.Unbounded;

package JSON_IO is

   use Ada.Strings.Unbounded;

   subtype JSON_String is Unbounded_String;

   function Get_String (Source : JSON_String; Key : String) return String;
   function Get_Float (Source : JSON_String; Key : String) return Long_Float;
   function Get_Integer (Source : JSON_String; Key : String) return Integer;

   function Read_File (Path : String) return JSON_String;

   type JSON_Builder is tagged private;

   function Create return JSON_Builder;
   procedure Add (Self : in out JSON_Builder; Key : String; Value : String);
   procedure Add (Self : in out JSON_Builder; Key : String; Value : Long_Float);
   procedure Add (Self : in out JSON_Builder; Key : String; Value : Integer);
   procedure Add_Bool (Self : in out JSON_Builder; Key : String; Value : Boolean);
   function To_String (Self : JSON_Builder) return String;

   type JSON_Array_Builder is tagged private;

   function Create_Array return JSON_Array_Builder;
   procedure Append (Self : in out JSON_Array_Builder; Value : String);
   function To_String (Self : JSON_Array_Builder) return String;

private
   type JSON_Builder is tagged record
      Buffer : Unbounded_String;
      Count  : Natural := 0;
   end record;

   type JSON_Array_Builder is tagged record
      Buffer : Unbounded_String;
      Count  : Natural := 0;
   end record;
end JSON_IO;
