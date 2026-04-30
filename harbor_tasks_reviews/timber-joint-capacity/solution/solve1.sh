#!/bin/bash
set -euo pipefail

# Milestone 1: LMDB storage with store/query/list subcommands

cat > /app/src/db_ops.ads << 'ADAEOF'
with Ada.Strings.Unbounded;

package DB_Ops is

   use Ada.Strings.Unbounded;

   procedure Open_DB (Path : String);
   procedure Close_DB;
   procedure Store_Record (Key : String; Value : String);
   function Get_Record (Key : String) return String;

   type Key_Array is array (Positive range <>) of Unbounded_String;
   type Key_Array_Access is access Key_Array;

   function List_Keys return Key_Array_Access;

end DB_Ops;
ADAEOF

cat > /app/src/db_ops.adb << 'ADAEOF'
with LMDB_Thin;
with Interfaces.C;
with Interfaces.C.Strings;
with System;
with Ada.Strings.Unbounded;

package body DB_Ops is

   use Interfaces.C;
   use Interfaces.C.Strings;
   use LMDB_Thin;
   use Ada.Strings.Unbounded;

   Env : aliased MDB_env_Access;
   DBI : aliased MDB_dbi;
   DB_Open : Boolean := False;

   procedure Open_DB (Path : String) is
      RC   : int;
      C_Path : chars_ptr := New_String (Path);
   begin
      if DB_Open then
         return;
      end if;
      RC := mdb_env_create (Env'Access);
      RC := mdb_env_set_mapsize (Env, 10 * 1024 * 1024);
      RC := mdb_env_open (Env, C_Path, MDB_NOSUBDIR, 8#0644#);
      Free (C_Path);
      declare
         Txn : aliased MDB_txn_Access;
      begin
         RC := mdb_txn_begin (Env, null, 0, Txn'Access);
         RC := mdb_dbi_open (Txn, Null_Ptr, MDB_CREATE, DBI'Access);
         RC := mdb_txn_commit (Txn);
      end;
      DB_Open := True;
   end Open_DB;

   procedure Close_DB is
   begin
      if DB_Open then
         mdb_env_close (Env);
         DB_Open := False;
      end if;
   end Close_DB;

   procedure Store_Record (Key : String; Value : String) is
      RC : int;
      Txn : aliased MDB_txn_Access;
      K : aliased MDB_val;
      V : aliased MDB_val;
   begin
      K.mv_size := Key'Length;
      K.mv_data := Key (Key'First)'Address;
      V.mv_size := Value'Length;
      V.mv_data := Value (Value'First)'Address;
      RC := mdb_txn_begin (Env, null, 0, Txn'Access);
      RC := mdb_put (Txn, DBI, K'Access, V'Access, 0);
      RC := mdb_txn_commit (Txn);
   end Store_Record;

   function Get_Record (Key : String) return String is
      RC : int;
      Txn : aliased MDB_txn_Access;
      K : aliased MDB_val;
      V : aliased MDB_val;
   begin
      K.mv_size := Key'Length;
      K.mv_data := Key (Key'First)'Address;
      RC := mdb_txn_begin (Env, null, 1, Txn'Access);
      RC := mdb_get (Txn, DBI, K'Access, V'Access);
      if RC /= 0 then
         mdb_txn_abort (Txn);
         return "";
      end if;
      declare
         Result : String (1 .. Natural (V.mv_size));
         for Result'Address use V.mv_data;
      begin
         mdb_txn_abort (Txn);
         return Result;
      end;
   end Get_Record;

   function List_Keys return Key_Array_Access is
      RC     : int;
      Txn    : aliased MDB_txn_Access;
      Cursor : aliased MDB_cursor_Access;
      K      : aliased MDB_val;
      V      : aliased MDB_val;
      Count  : Natural := 0;
      Temp   : array (1 .. 1000) of Unbounded_String;
   begin
      RC := mdb_txn_begin (Env, null, 1, Txn'Access);
      RC := mdb_cursor_open (Txn, DBI, Cursor'Access);
      RC := mdb_cursor_get (Cursor, K'Access, V'Access, MDB_FIRST);
      while RC = 0 loop
         Count := Count + 1;
         declare
            Key_Str : String (1 .. Natural (K.mv_size));
            for Key_Str'Address use K.mv_data;
         begin
            Temp (Count) := To_Unbounded_String (Key_Str);
         end;
         RC := mdb_cursor_get (Cursor, K'Access, V'Access, MDB_NEXT);
      end loop;
      mdb_cursor_close (Cursor);
      mdb_txn_abort (Txn);
      declare
         Result : Key_Array_Access := new Key_Array (1 .. Count);
      begin
         for I in 1 .. Count loop
            Result (I) := Temp (I);
         end loop;
         return Result;
      end;
   end List_Keys;

end DB_Ops;
ADAEOF

cat > /app/src/survey_io.ads << 'ADAEOF'
package Survey_IO is

   procedure Ingest_All_Surveys (Survey_Dir : String; DB_Path : String);
   procedure Ingest_All_Bays (Bay_Dir : String; DB_Path : String);
   procedure Print_Record (DB_Path : String; Joint_ID : String);
   procedure Print_All_IDs (DB_Path : String);

end Survey_IO;
ADAEOF

cat > /app/src/survey_io.adb << 'ADAEOF'
with Ada.Text_IO;
with Ada.Directories;
with Ada.Strings.Unbounded;
with JSON_IO;
with DB_Ops;

package body Survey_IO is

   use Ada.Text_IO;
   use Ada.Directories;
   use Ada.Strings.Unbounded;

   procedure Ingest_All_Surveys (Survey_Dir : String; DB_Path : String) is
      Search  : Search_Type;
      Dir_Ent : Directory_Entry_Type;
   begin
      DB_Ops.Open_DB (DB_Path);
      Start_Search (Search, Survey_Dir, "*.json");
      while More_Entries (Search) loop
         Get_Next_Entry (Search, Dir_Ent);
         declare
            Path    : constant String := Full_Name (Dir_Ent);
            Content : constant JSON_IO.JSON_String := JSON_IO.Read_File (Path);
            JID     : constant String := JSON_IO.Get_String (Content, "joint_id");
         begin
            DB_Ops.Store_Record (JID, To_String (Content));
         end;
      end loop;
      End_Search (Search);
   end Ingest_All_Surveys;

   procedure Ingest_All_Bays (Bay_Dir : String; DB_Path : String) is
      Search  : Search_Type;
      Dir_Ent : Directory_Entry_Type;
   begin
      DB_Ops.Open_DB (DB_Path);
      Start_Search (Search, Bay_Dir, "*.json");
      while More_Entries (Search) loop
         Get_Next_Entry (Search, Dir_Ent);
         declare
            Path    : constant String := Full_Name (Dir_Ent);
            Content : constant JSON_IO.JSON_String := JSON_IO.Read_File (Path);
            BID     : constant String := JSON_IO.Get_String (Content, "bay_id");
            Key     : constant String := "bay_" & BID;
         begin
            DB_Ops.Store_Record (Key, To_String (Content));
         end;
      end loop;
      End_Search (Search);
   end Ingest_All_Bays;

   procedure Print_Record (DB_Path : String; Joint_ID : String) is
      Val : constant String := DB_Ops.Get_Record (Joint_ID);
   begin
      if Val'Length = 0 then
         Put_Line ("Not found: " & Joint_ID);
      else
         Put_Line (Val);
      end if;
   end Print_Record;

   function Starts_With (S, Prefix : String) return Boolean is
   begin
      return S'Length >= Prefix'Length
        and then S (S'First .. S'First + Prefix'Length - 1) = Prefix;
   end Starts_With;

   procedure Print_All_IDs (DB_Path : String) is
      All_Keys : DB_Ops.Key_Array_Access := DB_Ops.List_Keys;
      Joint_Keys : array (1 .. 1000) of Unbounded_String;
      Count : Natural := 0;
      Sorted : Boolean := True;
      Temp : Unbounded_String;
   begin
      for I in All_Keys'Range loop
         declare
            K : constant String := To_String (All_Keys (I));
         begin
            if not Starts_With (K, "bay_") then
               Count := Count + 1;
               Joint_Keys (Count) := All_Keys (I);
            end if;
         end;
      end loop;
      loop
         Sorted := True;
         for I in 1 .. Count - 1 loop
            if To_String (Joint_Keys (I)) > To_String (Joint_Keys (I + 1)) then
               Temp := Joint_Keys (I);
               Joint_Keys (I) := Joint_Keys (I + 1);
               Joint_Keys (I + 1) := Temp;
               Sorted := False;
            end if;
         end loop;
         exit when Sorted;
      end loop;
      for I in 1 .. Count loop
         Put_Line (To_String (Joint_Keys (I)));
      end loop;
   end Print_All_IDs;

end Survey_IO;
ADAEOF

# Rewrite main.adb for milestone 1
cat > /app/src/main.adb << 'ADAEOF'
with Ada.Text_IO;
with Ada.Command_Line;
with Survey_IO;
with DB_Ops;

procedure Main is
   use Ada.Text_IO;
   use Ada.Command_Line;

   DB_Path    : constant String := "/app/db/joints.lmdb";
   Survey_Dir : constant String := "/app/data/surveys";
   Bay_Dir    : constant String := "/app/data/bays";
begin
   if Argument_Count < 1 then
      Put_Line ("Usage: joint_assess <store|query|list|analyze|report>");
      return;
   end if;

   declare
      Cmd : constant String := Argument (1);
   begin
      if Cmd = "store" then
         DB_Ops.Open_DB (DB_Path);
         Survey_IO.Ingest_All_Surveys (Survey_Dir, DB_Path);
         Survey_IO.Ingest_All_Bays (Bay_Dir, DB_Path);
         DB_Ops.Close_DB;
         Put_Line ("Stored all surveys.");
      elsif Cmd = "query" then
         if Argument_Count < 2 then
            Put_Line ("Usage: joint_assess query <joint_id>");
            return;
         end if;
         DB_Ops.Open_DB (DB_Path);
         Survey_IO.Print_Record (DB_Path, Argument (2));
         DB_Ops.Close_DB;
      elsif Cmd = "list" then
         DB_Ops.Open_DB (DB_Path);
         Survey_IO.Print_All_IDs (DB_Path);
         DB_Ops.Close_DB;
      else
         Put_Line ("Unknown command: " & Cmd);
      end if;
   end;
end Main;
ADAEOF

cd /app/src && gprbuild -P joint_assess.gpr 2>&1

# Run store to populate LMDB
/app/joint_assess store
