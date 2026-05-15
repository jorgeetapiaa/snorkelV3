#!/usr/bin/env bash
set -euo pipefail

mkdir -p /opt/bdd-engine/src /opt/bdd-engine/bin /var/lib/bdd-engine

cat > /opt/bdd-engine/src/Main.hs << 'HASKELL_EOF'
module Main where

import Data.IORef
import qualified Data.IntMap.Strict as IM
import Data.IntMap.Strict (IntMap)
import qualified Data.Map.Strict as Map
import Data.Map.Strict (Map)
import qualified Data.Set as Set
import Data.Set (Set)
import Data.Bits ((.&.), (.|.), xor, shiftL, shiftR)
import Data.Word (Word64)
import Data.Char (isDigit, isSpace)
import Data.List (intercalate, foldl')
import Control.Monad (foldM, forM, forM_)

-- ── JSON AST ───────────────────────────────────────────────────
data JV = JNull | JBool Bool | JInt Integer | JStr String | JArr [JV] | JObj [(String, JV)]
  deriving (Show, Eq)

-- ── JSON parser ────────────────────────────────────────────────
skipWS :: String -> String
skipWS = dropWhile isSpace

parseJV :: String -> (JV, String)
parseJV s0 = case skipWS s0 of
  ('"':rest) -> let (x, r) = parseStr rest in (JStr x, r)
  ('{':rest) -> parseObj (skipWS rest)
  ('[':rest) -> parseArr (skipWS rest)
  ('t':'r':'u':'e':rest) -> (JBool True, rest)
  ('f':'a':'l':'s':'e':rest) -> (JBool False, rest)
  ('n':'u':'l':'l':rest) -> (JNull, rest)
  s -> parseNum s

parseStr :: String -> (String, String)
parseStr = go ""
  where
    go acc ('"':r) = (reverse acc, r)
    go acc ('\\':c:r) =
      let real = case c of
            'n' -> '\n'; 't' -> '\t'; 'r' -> '\r'
            '"' -> '"'; '\\' -> '\\'; '/' -> '/'; 'b' -> '\b'; 'f' -> '\f'
            _ -> c
      in go (real:acc) r
    go acc (c:r) = go (c:acc) r
    go _ [] = error "unterminated string"

parseNum :: String -> (JV, String)
parseNum s =
  let (numStr, rest) = span (\c -> isDigit c || c == '-') s
  in (JInt (read numStr :: Integer), rest)

parseObj :: String -> (JV, String)
parseObj s0 = case skipWS s0 of
  ('}':rest) -> (JObj [], rest)
  _ -> goObj s0 []
  where
    goObj str acc = case skipWS str of
      ('"':rest) ->
        let (k, r1) = parseStr rest
            r2 = skipWS r1
            r3 = case r2 of (':':x) -> x; _ -> error "expected ':'"
            (v, r4) = parseJV r3
            r5 = skipWS r4
        in case r5 of
             (',':r6) -> goObj r6 ((k,v):acc)
             ('}':r6) -> (JObj (reverse ((k,v):acc)), r6)
             _ -> error "expected , or }"
      _ -> error "expected key"

parseArr :: String -> (JV, String)
parseArr s0 = case skipWS s0 of
  (']':rest) -> (JArr [], rest)
  _ -> goArr s0 []
  where
    goArr str acc =
      let (v, r1) = parseJV (skipWS str)
          r2 = skipWS r1
      in case r2 of
           (',':r3) -> goArr r3 (v:acc)
           (']':r3) -> (JArr (reverse (v:acc)), r3)
           _ -> error "expected , or ]"

parseJson :: String -> JV
parseJson = fst . parseJV . skipWS

-- ── JSON helpers ───────────────────────────────────────────────
jObj :: JV -> [(String, JV)]
jObj (JObj kvs) = kvs
jObj _ = error "expected object"

jArr :: JV -> [JV]
jArr (JArr xs) = xs
jArr _ = error "expected array"

jStr :: JV -> String
jStr (JStr s) = s
jStr _ = error "expected string"

jBool :: JV -> Bool
jBool (JBool b) = b
jBool _ = error "expected bool"

jInt :: JV -> Integer
jInt (JInt n) = n
jInt _ = error "expected int"

jLook :: String -> JV -> JV
jLook k v = case lookup k (jObj v) of
  Just x -> x
  Nothing -> error ("missing key " ++ k)

-- ── JSON encoder ───────────────────────────────────────────────
escapeStr :: String -> String
escapeStr = concatMap esc
  where
    esc '"' = "\\\""
    esc '\\' = "\\\\"
    esc '\n' = "\\n"
    esc '\t' = "\\t"
    esc '\r' = "\\r"
    esc c = [c]

encS :: String -> String
encS s = '"' : escapeStr s ++ "\""

encB :: Bool -> String
encB True = "true"
encB False = "false"

encI :: Integer -> String
encI = show

encInt :: Int -> String
encInt = show

encArr :: [String] -> String
encArr xs = "[" ++ intercalate "," xs ++ "]"

encObj :: [(String, String)] -> String
encObj kvs = "{" ++ intercalate "," [encS k ++ ":" ++ v | (k, v) <- kvs] ++ "}"

encJV :: JV -> String
encJV JNull = "null"
encJV (JBool b) = encB b
encJV (JInt n) = encI n
encJV (JStr s) = encS s
encJV (JArr xs) = encArr (map encJV xs)
encJV (JObj kvs) = encObj [(k, encJV v) | (k, v) <- kvs]

-- ── BDD core ───────────────────────────────────────────────────
data Node = Terminal Bool | Internal Int Int Int deriving (Eq, Show)

data BDD = BDD
  { bddNodes :: IORef (IntMap Node)
  , bddCount :: IORef Int
  , bddUnique :: IORef (Map (Int, Int, Int) Int)
  , bddApplyMemo :: IORef (Map (String, Int, Int) Int)
  , bddIteMemo :: IORef (Map (Int, Int, Int) Int)
  , bddComposeMemo :: IORef (Map (Int, Int, Int) Int)
  , bddRestrictMemo :: IORef (Map (Int, Bool, Int) Int)
  }

newBDD :: IO BDD
newBDD = BDD
  <$> newIORef (IM.fromList [(0, Terminal False), (1, Terminal True)])
  <*> newIORef 2
  <*> newIORef Map.empty
  <*> newIORef Map.empty
  <*> newIORef Map.empty
  <*> newIORef Map.empty
  <*> newIORef Map.empty

getNode :: BDD -> Int -> IO Node
getNode b i = do
  ns <- readIORef (bddNodes b)
  case IM.lookup i ns of
    Just n -> return n
    Nothing -> error ("missing node " ++ show i)

isTerminal :: Node -> Bool
isTerminal (Terminal _) = True
isTerminal _ = False

nodeVar :: Node -> Int
nodeVar (Internal v _ _) = v
nodeVar _ = 1000000000

mkNode :: BDD -> Int -> Int -> Int -> IO Int
mkNode b var low high
  | low == high = return low
  | otherwise = do
      u <- readIORef (bddUnique b)
      case Map.lookup (var, low, high) u of
        Just nid -> return nid
        Nothing -> do
          ns <- readIORef (bddNodes b)
          c <- readIORef (bddCount b)
          writeIORef (bddNodes b) (IM.insert c (Internal var low high) ns)
          writeIORef (bddCount b) (c + 1)
          writeIORef (bddUnique b) (Map.insert (var, low, high) c u)
          return c

bddApply :: BDD -> String -> Int -> Int -> IO Int
bddApply b op a c = do
  na <- getNode b a
  nc <- getNode b c
  case (na, nc) of
    (Terminal av, Terminal cv) ->
      let r = case op of
            "and" -> av && cv
            "or"  -> av || cv
            "xor" -> av /= cv
            _ -> error ("bad op: " ++ op)
      in return (if r then 1 else 0)
    _ -> do
      memo <- readIORef (bddApplyMemo b)
      case Map.lookup (op, a, c) memo of
        Just r -> return r
        Nothing -> do
          let av = nodeVar na
              cv = nodeVar nc
              top = min av cv
              (aL, aH) = case na of
                Internal v l h | v == top -> (l, h)
                _ -> (a, a)
              (cL, cH) = case nc of
                Internal v l h | v == top -> (l, h)
                _ -> (c, c)
          rL <- bddApply b op aL cL
          rH <- bddApply b op aH cH
          rId <- mkNode b top rL rH
          modifyIORef' (bddApplyMemo b) (Map.insert (op, a, c) rId)
          return rId

bddNeg :: BDD -> Int -> IO Int
bddNeg b a = bddApply b "xor" a 1

bddIte :: BDD -> Int -> Int -> Int -> IO Int
bddIte b c t e
  | c == 1 = return t
  | c == 0 = return e
  | t == e = return t
  | t == 1 && e == 0 = return c
  | t == 0 && e == 1 = bddNeg b c
  | otherwise = do
      memo <- readIORef (bddIteMemo b)
      case Map.lookup (c, t, e) memo of
        Just r -> return r
        Nothing -> do
          nc <- getNode b c
          nt <- getNode b t
          ne <- getNode b e
          let cv = nodeVar nc
              tv = nodeVar nt
              ev = nodeVar ne
              top = minimum [cv, tv, ev]
              cof n nd vv = case nd of
                Internal w l h | w == vv -> (l, h)
                _ -> (n, n)
              (cL, cH) = cof c nc top
              (tL, tH) = cof t nt top
              (eL, eH) = cof e ne top
          rL <- bddIte b cL tL eL
          rH <- bddIte b cH tH eH
          rId <- mkNode b top rL rH
          modifyIORef' (bddIteMemo b) (Map.insert (c, t, e) rId)
          return rId

bddRestrict :: BDD -> Int -> Bool -> Int -> IO Int
bddRestrict b var val f = do
  nf <- getNode b f
  case nf of
    Terminal _ -> return f
    Internal v l h
      | v > var -> return f
      | v == var -> return (if val then h else l)
      | otherwise -> do
          memo <- readIORef (bddRestrictMemo b)
          case Map.lookup (var, val, f) memo of
            Just r -> return r
            Nothing -> do
              rL <- bddRestrict b var val l
              rH <- bddRestrict b var val h
              rId <- mkNode b v rL rH
              modifyIORef' (bddRestrictMemo b) (Map.insert (var, val, f) rId)
              return rId

bddCompose :: BDD -> Int -> Int -> Int -> IO Int
bddCompose b var g f = do
  nf <- getNode b f
  case nf of
    Terminal _ -> return f
    Internal v l h
      | v > var -> return f
      | otherwise -> do
          memo <- readIORef (bddComposeMemo b)
          case Map.lookup (var, g, f) memo of
            Just r -> return r
            Nothing -> do
              rId <- if v < var
                then do
                  rL <- bddCompose b var g l
                  rH <- bddCompose b var g h
                  varNode <- mkNode b v 0 1
                  bddIte b varNode rH rL
                else bddIte b g h l
              modifyIORef' (bddComposeMemo b) (Map.insert (var, g, f) rId)
              return rId

bddExistsVar :: BDD -> Int -> Int -> IO Int
bddExistsVar b var f = do
  l <- bddRestrict b var False f
  h <- bddRestrict b var True f
  bddApply b "or" l h

bddForallVar :: BDD -> Int -> Int -> IO Int
bddForallVar b var f = do
  l <- bddRestrict b var False f
  h <- bddRestrict b var True f
  bddApply b "and" l h

bddReachable :: BDD -> Int -> IO (Set Int)
bddReachable b root = go Set.empty [root]
  where
    go acc [] = return acc
    go acc (n:rest)
      | Set.member n acc = go acc rest
      | otherwise = do
          nd <- getNode b n
          case nd of
            Terminal _ -> go (Set.insert n acc) rest
            Internal _ l h -> go (Set.insert n acc) (l:h:rest)

bddModelCount :: BDD -> Int -> Int -> IO Integer
bddModelCount b numVars root = do
  memo <- newIORef (Map.empty :: Map (Int, Int) Integer)
  let go n level
        | n == 0 = return 0
        | n == 1 = return (2 ^ (numVars - level))
        | otherwise = do
            m <- readIORef memo
            case Map.lookup (n, level) m of
              Just r -> return r
              Nothing -> do
                nd <- getNode b n
                case nd of
                  Internal v l h -> do
                    let skipped = v - level
                    cl <- go l (v + 1)
                    ch <- go h (v + 1)
                    let r = (2 ^ skipped) * (cl + ch)
                    modifyIORef' memo (Map.insert (n, level) r)
                    return r
                  _ -> error "imp"
  go root 0

bddEval :: BDD -> [(Int, Bool)] -> Int -> IO Bool
bddEval b assignments root = go root
  where
    go n = do
      nd <- getNode b n
      case nd of
        Terminal v -> return v
        Internal v l h -> case lookup v assignments of
          Just True -> go h
          Just False -> go l
          Nothing -> error "missing assignment"

bddLexSmallest :: BDD -> Int -> [String] -> Int -> IO (Maybe [(String, Bool)])
bddLexSmallest b numVars varOrder root
  | root == 0 = return Nothing
  | otherwise = Just <$> go root 0 []
  where
    go cur nextVar acc
      | cur == 1 = return (reverse acc ++ [(varOrder !! i, False) | i <- [nextVar..numVars-1]])
      | otherwise = do
          nd <- getNode b cur
          case nd of
            Internal v l h -> do
              let pad = [(varOrder !! i, False) | i <- [nextVar..v-1]]
                  padRev = reverse pad
              if l /= 0
                then go l (v+1) ((varOrder !! v, False) : padRev ++ acc)
                else go h (v+1) ((varOrder !! v, True) : padRev ++ acc)
            _ -> error "shouldn't"

bddWMC :: BDD -> Map Int Integer -> Integer -> Int -> IO Integer
bddWMC b weights modulus root = do
  memo <- newIORef (Map.empty :: Map Int Integer)
  let go n
        | n == 0 = return 0
        | n == 1 = return (1 `mod` modulus)
        | otherwise = do
            m <- readIORef memo
            case Map.lookup n m of
              Just r -> return r
              Nothing -> do
                nd <- getNode b n
                case nd of
                  Internal v l h -> do
                    let w = (Map.findWithDefault 0 v weights) `mod` modulus
                        wn = (modulus + 1 - w) `mod` modulus
                    cl <- go l
                    ch <- go h
                    let r = (w * ch + wn * cl) `mod` modulus
                    modifyIORef' memo (Map.insert n r)
                    return r
                  _ -> error "imp"
  go root

-- ── New brutal queries ─────────────────────────────────────────
bddPathCount :: BDD -> Int -> IO Integer
bddPathCount b root = do
  memo <- newIORef (Map.empty :: Map Int Integer)
  let go n
        | n == 0 = return 0
        | n == 1 = return 1
        | otherwise = do
            m <- readIORef memo
            case Map.lookup n m of
              Just r -> return r
              Nothing -> do
                nd <- getNode b n
                case nd of
                  Internal _ l h -> do
                    cl <- go l
                    ch <- go h
                    let r = cl + ch
                    modifyIORef' memo (Map.insert n r)
                    return r
                  _ -> error "imp"
  go root

bddEssentialVars :: BDD -> [String] -> Map String Int -> Int -> IO [String]
bddEssentialVars b varOrder varIdx root
  | root == 0 = return []
  | otherwise = do
      results <- forM varOrder $ \name -> case Map.lookup name varIdx of
        Nothing -> return Nothing
        Just idx -> do
          l <- bddRestrict b idx False root
          h <- bddRestrict b idx True root
          return (if l == 0 || h == 0 then Just name else Nothing)
      return [n | Just n <- results]

fnvOffset :: Integer
fnvOffset = 14695981039346656037

fnvPrime :: Integer
fnvPrime = 1099511628211

fnvMask :: Integer
fnvMask = (1 `shiftL` 64) - 1

stepFnv :: Integer -> Integer -> Integer
stepFnv h byte = ((h `xor` byte) * fnvPrime) .&. fnvMask

bigEndianBytes :: Int -> Integer -> [Integer]
bigEndianBytes n v =
  [(v `shiftR` ((n - 1 - i) * 8)) .&. 0xff | i <- [0..n-1]]

bddSupportVars :: BDD -> [String] -> Int -> IO [String]
bddSupportVars b varOrder root
  | root == 0 || root == 1 = return []
  | otherwise = do
      reach <- bddReachable b root
      idxsList <- forM (Set.toAscList reach) $ \nid -> do
        nd <- getNode b nid
        case nd of
          Internal v _ _ -> return (Just v)
          _ -> return Nothing
      let idxs = Set.fromList [v | Just v <- idxsList]
      return [varOrder !! v | v <- Set.toAscList idxs]

bddModelCountFrom :: BDD -> Int -> Int -> Int -> IO Integer
bddModelCountFrom b numVars startNode startLevel = do
  memo <- newIORef (Map.empty :: Map (Int, Int) Integer)
  let go n lvl
        | n == 0 = return 0
        | n == 1 = return (2 ^ (numVars - lvl))
        | otherwise = do
            m <- readIORef memo
            case Map.lookup (n, lvl) m of
              Just r -> return r
              Nothing -> do
                nd <- getNode b n
                case nd of
                  Internal v l h -> do
                    let skipped = v - lvl
                    cl <- go l (v + 1)
                    ch <- go h (v + 1)
                    let r = (2 ^ skipped) * (cl + ch)
                    modifyIORef' memo (Map.insert (n, lvl) r)
                    return r
                  _ -> error "imp"
  go startNode startLevel

bddKthLexModel :: BDD -> Integer -> Int -> [String] -> Int -> IO (Maybe [(String, Bool)])
bddKthLexModel b k numVars varOrder root
  | root == 0 = return Nothing
  | k < 0 = return Nothing
  | otherwise = do
      total <- bddModelCount b numVars root
      if k >= total
        then return Nothing
        else do
          assignmentRef <- newIORef ([] :: [(String, Bool)])
          let walk cur level remaining
                | cur == 1 = do
                    forM_ [level .. numVars - 1] $ \j -> do
                      let bit = (remaining `shiftR` (numVars - 1 - j)) .&. 1
                      modifyIORef' assignmentRef ((varOrder !! j, bit == 1) :)
                | otherwise = do
                    nd <- getNode b cur
                    case nd of
                      Internal v lo hi -> do
                        perCombo <- bddModelCountFrom b numVars cur v
                        let skipped = v - level
                            comboIdx = remaining `div` perCombo
                            subK = remaining `mod` perCombo
                        forM_ [0 .. skipped - 1] $ \j -> do
                          let bit = (comboIdx `shiftR` (skipped - 1 - j)) .&. 1
                          modifyIORef' assignmentRef ((varOrder !! (level + j), bit == 1) :)
                        lowCount <- if lo == 0
                                       then return 0
                                       else bddModelCountFrom b numVars lo (v + 1)
                        if subK < lowCount
                          then do
                            modifyIORef' assignmentRef ((varOrder !! v, False) :)
                            walk lo (v + 1) subK
                          else do
                            modifyIORef' assignmentRef ((varOrder !! v, True) :)
                            walk hi (v + 1) (subK - lowCount)
                      _ -> error "kth: terminal mid-walk"
          walk root 0 k
          rev <- readIORef assignmentRef
          return (Just (reverse rev))

bddCanonicalHash :: BDD -> Int -> IO Integer
bddCanonicalHash b root = do
  reach <- bddReachable b root
  let ids = Set.toAscList reach
  foldM (\h nid -> do
    nd <- getNode b nid
    let header = bigEndianBytes 8 (fromIntegral nid)
    case nd of
      Terminal v ->
        let payload = header
                  ++ [0xff]
                  ++ [if v then 1 else 0]
        in return (foldl' stepFnv h payload)
      Internal vIdx lo hi ->
        let payload = header
                  ++ [0x00]
                  ++ bigEndianBytes 4 (fromIntegral vIdx)
                  ++ bigEndianBytes 8 (fromIntegral lo)
                  ++ bigEndianBytes 8 (fromIntegral hi)
        in return (foldl' stepFnv h payload)
    ) fnvOffset ids

-- ── NNF transformation (with cardinality and nand/nor) ─────────
nnf :: Bool -> JV -> JV
nnf negated expr =
  let op = jStr (jLook "op" expr) in
  case op of
    "var" ->
      if negated
        then JObj [("op", JStr "not"), ("arg", JObj [("op", JStr "var"), ("name", jLook "name" expr)])]
        else JObj [("op", JStr "var"), ("name", jLook "name" expr)]
    "const" ->
      let v = jBool (jLook "value" expr)
      in JObj [("op", JStr "const"), ("value", JBool (if negated then not v else v))]
    "not" -> nnf (not negated) (jLook "arg" expr)
    "implies" ->
      let a = jLook "left" expr
          b = jLook "right" expr
      in if negated
        then JObj [("op", JStr "and"), ("args", JArr [nnf False a, nnf True b])]
        else JObj [("op", JStr "or"), ("args", JArr [nnf True a, nnf False b])]
    "iff" ->
      let a = jLook "left" expr
          b = jLook "right" expr
      in if negated
        then JObj [("op", JStr "xor"), ("args", JArr [nnf False a, nnf False b])]
        else JObj [("op", JStr "or"), ("args", JArr [
                JObj [("op", JStr "and"), ("args", JArr [nnf False a, nnf False b])],
                JObj [("op", JStr "and"), ("args", JArr [nnf True a, nnf True b])]
              ])]
    "and" ->
      let args = jArr (jLook "args" expr)
          newOp = if negated then "or" else "and"
      in JObj [("op", JStr newOp), ("args", JArr [nnf negated x | x <- args])]
    "or" ->
      let args = jArr (jLook "args" expr)
          newOp = if negated then "and" else "or"
      in JObj [("op", JStr newOp), ("args", JArr [nnf negated x | x <- args])]
    "xor" ->
      let args = jArr (jLook "args" expr)
      in if negated
        then case args of
          (a:rest) -> JObj [("op", JStr "xor"), ("args", JArr (nnf True a : [nnf False x | x <- rest]))]
          _ -> error "empty xor"
        else JObj [("op", JStr "xor"), ("args", JArr [nnf False x | x <- args])]
    "nand" ->
      let args = jArr (jLook "args" expr)
          newOp = if negated then "and" else "or"
          flip' = not negated
      in JObj [("op", JStr newOp), ("args", JArr [nnf flip' x | x <- args])]
    "nor" ->
      let args = jArr (jLook "args" expr)
          newOp = if negated then "or" else "and"
          flip' = not negated
      in JObj [("op", JStr newOp), ("args", JArr [nnf flip' x | x <- args])]
    "at_least" ->
      let k = jInt (jLook "k" expr)
          args = jArr (jLook "args" expr)
          argsN = [nnf False x | x <- args]
      in if negated
         then JObj [("op", JStr "at_most"), ("k", JInt (k - 1)), ("args", JArr argsN)]
         else JObj [("op", JStr "at_least"), ("k", JInt k), ("args", JArr argsN)]
    "at_most" ->
      let k = jInt (jLook "k" expr)
          args = jArr (jLook "args" expr)
          argsN = [nnf False x | x <- args]
      in if negated
         then JObj [("op", JStr "at_least"), ("k", JInt (k + 1)), ("args", JArr argsN)]
         else JObj [("op", JStr "at_most"), ("k", JInt k), ("args", JArr argsN)]
    "exactly" ->
      let k = jInt (jLook "k" expr)
          args = jArr (jLook "args" expr)
          argsN = [nnf False x | x <- args]
      in if negated
         then JObj [("op", JStr "or"), ("args", JArr [
                JObj [("op", JStr "at_least"), ("k", JInt (k + 1)), ("args", JArr argsN)],
                JObj [("op", JStr "at_most"), ("k", JInt (k - 1)), ("args", JArr argsN)]
              ])]
         else JObj [("op", JStr "exactly"), ("k", JInt k), ("args", JArr argsN)]
    "majority" ->
      let args = jArr (jLook "args" expr)
          n = length args
          threshold = fromIntegral ((n `div` 2) + 1) :: Integer
          half = fromIntegral (n `div` 2) :: Integer
          argsN = [nnf False x | x <- args]
      in if negated
         then JObj [("op", JStr "at_most"), ("k", JInt half), ("args", JArr argsN)]
         else JObj [("op", JStr "at_least"), ("k", JInt threshold), ("args", JArr argsN)]
    _ -> error ("bad op: " ++ op)

-- ── Build NNF expression into BDD (handles cardinality) ────────
buildAtLeast :: BDD -> Map String Int -> Integer -> [JV] -> IO Int
buildAtLeast b varIdx k args
  | k <= 0 = return 1
  | k > fromIntegral (length args) = return 0
  | null args = return 0
  | otherwise = case args of
      (a:rest) -> do
        a0 <- buildNNF b varIdx a
        rWith <- buildAtLeast b varIdx (k - 1) rest
        rWithout <- buildAtLeast b varIdx k rest
        bddIte b a0 rWith rWithout
      [] -> return 0

buildAtMost :: BDD -> Map String Int -> Integer -> [JV] -> IO Int
buildAtMost b varIdx k args
  | k >= fromIntegral (length args) = return 1
  | k < 0 = return 0
  | null args = return 1
  | otherwise = case args of
      (a:rest) -> do
        a0 <- buildNNF b varIdx a
        rWith <- buildAtMost b varIdx (k - 1) rest
        rWithout <- buildAtMost b varIdx k rest
        bddIte b a0 rWith rWithout
      [] -> return 1

buildNNF :: BDD -> Map String Int -> JV -> IO Int
buildNNF b varIdx expr =
  let op = jStr (jLook "op" expr) in
  case op of
    "var" -> do
      let nm = jStr (jLook "name" expr)
      case Map.lookup nm varIdx of
        Just v -> mkNode b v 0 1
        Nothing -> error ("var: " ++ nm)
    "const" -> return (if jBool (jLook "value" expr) then 1 else 0)
    "not" -> do
      let inner = jLook "arg" expr
      case jStr (jLook "op" inner) of
        "var" -> do
          let nm = jStr (jLook "name" inner)
          case Map.lookup nm varIdx of
            Just v -> mkNode b v 1 0
            Nothing -> error ("var: " ++ nm)
        "const" -> return (if jBool (jLook "value" inner) then 0 else 1)
        _ -> error "non-NNF not"
    _ | op `elem` ["and", "or", "xor"] -> do
      let args = jArr (jLook "args" expr)
      case args of
        (a0:rest) -> do
          r0 <- buildNNF b varIdx a0
          foldM (\acc sub -> do
            s <- buildNNF b varIdx sub
            bddApply b op acc s) r0 rest
        _ -> error "empty args"
    "at_least" -> do
      let k = jInt (jLook "k" expr)
          args = jArr (jLook "args" expr)
      buildAtLeast b varIdx k args
    "at_most" -> do
      let k = jInt (jLook "k" expr)
          args = jArr (jLook "args" expr)
      buildAtMost b varIdx k args
    "exactly" -> do
      let k = jInt (jLook "k" expr)
          args = jArr (jLook "args" expr)
      a <- buildAtLeast b varIdx k args
      bb <- buildAtMost b varIdx k args
      bddApply b "and" a bb
    _ -> error ("bad op: " ++ op)

-- ── Encoders for outputs ───────────────────────────────────────
encNode :: Int -> Node -> String
encNode i (Terminal v) = encObj [("id", encInt i), ("kind", encS "terminal"), ("value", encB v)]
encNode i (Internal v l h) = encObj
  [("id", encInt i), ("kind", encS "internal"),
   ("var_index", encInt v), ("low", encInt l), ("high", encInt h)]

writeManifest :: JV -> [JV] -> IO ()
writeManifest spec formulasNNF = do
  let varOrder = jLook "variable_order" spec
      numVars = length (jArr varOrder)
      operations = jLook "operations" spec
      queries = jLook "queries" spec
      stats = encObj
        [ ("num_formulas", encInt (length formulasNNF))
        , ("num_operations", encInt (length (jArr operations)))
        , ("num_queries", encInt (length (jArr queries)))
        ]
      out = encObj
        [ ("variable_order", encJV varOrder)
        , ("num_vars", encInt numVars)
        , ("formulas", encArr [encJV f | f <- formulasNNF])
        , ("operations", encJV operations)
        , ("queries", encJV queries)
        , ("stats", stats)
        ]
  writeFile "/var/lib/bdd-engine/manifest.json" out

writeManager :: BDD -> [(String, Int)] -> IO ()
writeManager b formulaRoots = do
  ns <- readIORef (bddNodes b)
  am <- readIORef (bddApplyMemo b)
  let nodeArr = encArr [encNode i n | (i, n) <- IM.toAscList ns]
      formObj = encObj [(name, encObj [("root", encInt root)]) | (name, root) <- formulaRoots]
      total = IM.size ns
      stats = encObj
        [ ("total_nodes", encInt total)
        , ("internal_nodes", encInt (total - 2))
        , ("terminal_nodes", encInt 2)
        , ("apply_calls", encInt (Map.size am))
        ]
      out = encObj [("node_table", nodeArr), ("formulas", formObj), ("stats", stats)]
  writeFile "/var/lib/bdd-engine/manager.json" out

writeExtended :: BDD -> [(String, Int)] -> [(String, Int)] -> IO ()
writeExtended b formulaRoots opRoots = do
  ns <- readIORef (bddNodes b)
  am <- readIORef (bddApplyMemo b)
  im <- readIORef (bddIteMemo b)
  cm <- readIORef (bddComposeMemo b)
  rm <- readIORef (bddRestrictMemo b)
  opEntries <- forM opRoots $ \(name, root) -> do
    rs <- bddReachable b root
    return (name, encObj [("root", encInt root), ("node_count", encInt (Set.size rs))])
  let nodeArr = encArr [encNode i n | (i, n) <- IM.toAscList ns]
      formObj = encObj [(name, encObj [("root", encInt root)]) | (name, root) <- formulaRoots]
      opsObj = encObj opEntries
      total = IM.size ns
      stats = encObj
        [ ("total_nodes", encInt total)
        , ("internal_nodes", encInt (total - 2))
        , ("apply_calls", encInt (Map.size am))
        , ("ite_calls", encInt (Map.size im))
        , ("compose_calls", encInt (Map.size cm))
        , ("restrict_calls", encInt (Map.size rm))
        ]
      out = encObj
        [ ("node_table", nodeArr)
        , ("formulas", formObj)
        , ("operations", opsObj)
        , ("stats", stats)
        ]
  writeFile "/var/lib/bdd-engine/extended.json" out

writeQueries :: BDD -> Int -> [String] -> Map String Int -> [(String, Int)] -> [JV] -> IO ()
writeQueries b numVars varOrder varIdx allRoots queriesArr = do
  results <- forM (zip [0..] queriesArr) $ \(i, q) -> do
    let target = jStr (jLook "target" q)
        kind = jStr (jLook "kind" q)
        root = case lookup target allRoots of
          Just r -> r
          Nothing -> error ("unknown target: " ++ target)
    (resultStr, satFlag, extra) <- case kind of
      "is_satisfiable" -> do
        let v = root /= 0
        return (encB v, Just v, [])
      "model_count" -> do
        c <- bddModelCount b numVars root
        return (encI c, Nothing, [])
      "node_count" -> do
        rs <- bddReachable b root
        return (encInt (Set.size rs), Nothing, [])
      "evaluate" -> do
        let ass = jObj (jLook "assignment" q)
            assByIdx = [(case Map.lookup name varIdx of
                          Just v -> v
                          Nothing -> error ("missing " ++ name), jBool val) | (name, val) <- ass]
        v <- bddEval b assByIdx root
        return (encB v, Nothing, [("assignment", encJV (jLook "assignment" q))])
      "lex_smallest_model" -> do
        m <- bddLexSmallest b numVars varOrder root
        let rs = case m of
              Nothing -> "null"
              Just kvs -> encObj [(k, encB v) | (k, v) <- kvs]
        return (rs, Nothing, [])
      "weighted_model_count_mod" -> do
        let ws = jObj (jLook "weights" q)
            weightsByIdx = Map.fromList
              [(case Map.lookup name varIdx of
                  Just v -> v
                  Nothing -> error ("missing weight " ++ name), jInt val) | (name, val) <- ws]
            modulus = jInt (jLook "modulus" q)
        v <- bddWMC b weightsByIdx modulus root
        return (encI v, Nothing, [("weights", encJV (jLook "weights" q)), ("modulus", encI modulus)])
      "path_count" -> do
        c <- bddPathCount b root
        return (encI c, Nothing, [])
      "essential_vars" -> do
        vs <- bddEssentialVars b varOrder varIdx root
        return (encArr [encS v | v <- vs], Nothing, [])
      "canonical_hash_64" -> do
        h <- bddCanonicalHash b root
        return (encI h, Nothing, [])
      "support_vars" -> do
        vs <- bddSupportVars b varOrder root
        return (encArr [encS v | v <- vs], Nothing, [])
      "kth_lex_model" -> do
        let kVal = jInt (jLook "k" q)
        m <- bddKthLexModel b kVal numVars varOrder root
        let rs = case m of
              Nothing -> "null"
              Just kvs -> encObj [(k, encB v) | (k, v) <- kvs]
        return (rs, Nothing, [("k", encI kVal)])
      _ -> error ("kind: " ++ kind)
    let baseFields = [("index", encInt i), ("target", encS target), ("kind", encS kind), ("result", resultStr)]
    return (encObj (baseFields ++ extra), satFlag)
  let resultStrs = map fst results
      satCount = length [() | (_, Just True) <- results]
      unsatCount = length [() | (_, Just False) <- results]
      stats = encObj
        [ ("total_queries", encInt (length queriesArr))
        , ("satisfiable_count", encInt satCount)
        , ("unsatisfiable_count", encInt unsatCount)
        ]
      out = encObj [("results", encArr resultStrs), ("stats", stats)]
  writeFile "/var/lib/bdd-engine/queries.json" out

-- ── Main ───────────────────────────────────────────────────────
main :: IO ()
main = do
  raw <- readFile "/srv/bdd-spec/spec.json"
  let spec = parseJson raw
  let varOrder = map jStr (jArr (jLook "variable_order" spec))
  let varIdx = Map.fromList (zip varOrder [0..])
  let numVars = length varOrder
  let formulasArr = jArr (jLook "formulas" spec)
  let operationsArr = jArr (jLook "operations" spec)
  let queriesArr = jArr (jLook "queries" spec)

  let formulasNNF = [JObj [("name", jLook "name" f), ("expr", nnf False (jLook "expr" f))] | f <- formulasArr]

  writeManifest spec formulasNNF

  b <- newBDD

  formulaRoots <- foldM (\acc f -> do
    let name = jStr (jLook "name" f)
        expr = jLook "expr" f
    root <- buildNNF b varIdx expr
    return (acc ++ [(name, root)])
   ) [] formulasNNF

  writeManager b formulaRoots

  let initialEnv = Map.fromList formulaRoots
  (opRoots, _finalEnv) <- foldM (\(acc, env) o -> do
    let name = jStr (jLook "name" o)
        op = jStr (jLook "op" o)
        getRef key = case Map.lookup (jStr (jLook key o)) env of
          Just v -> v
          Nothing -> error ("ref " ++ key ++ ": " ++ jStr (jLook key o))
        getVar key = case Map.lookup (jStr (jLook key o)) varIdx of
          Just v -> v
          Nothing -> error ("var " ++ key)
    root <- case op of
      "and" -> bddApply b "and" (getRef "left") (getRef "right")
      "or"  -> bddApply b "or" (getRef "left") (getRef "right")
      "xor" -> bddApply b "xor" (getRef "left") (getRef "right")
      "not" -> bddNeg b (getRef "operand")
      "implies" -> do
        nl <- bddNeg b (getRef "left")
        bddApply b "or" nl (getRef "right")
      "iff" -> do
        x <- bddApply b "xor" (getRef "left") (getRef "right")
        bddNeg b x
      "ite" -> bddIte b (getRef "cond") (getRef "then") (getRef "else")
      "compose" -> bddCompose b (getVar "var") (getRef "with") (getRef "target")
      "restrict" -> bddRestrict b (getVar "var") (jBool (jLook "value" o)) (getRef "target")
      "exists" -> do
        let vars = map jStr (jArr (jLook "vars" o))
            target = getRef "target"
        foldM (\cur vn -> case Map.lookup vn varIdx of
          Just vi -> bddExistsVar b vi cur
          Nothing -> error ("var " ++ vn)) target vars
      "forall" -> do
        let vars = map jStr (jArr (jLook "vars" o))
            target = getRef "target"
        foldM (\cur vn -> case Map.lookup vn varIdx of
          Just vi -> bddForallVar b vi cur
          Nothing -> error ("var " ++ vn)) target vars
      "relprod" -> do
        let lr = getRef "left"
            rr = getRef "right"
            vars = map jStr (jArr (jLook "vars" o))
        conj <- bddApply b "and" lr rr
        foldM (\cur vn -> case Map.lookup vn varIdx of
          Just vi -> bddExistsVar b vi cur
          Nothing -> error ("var " ++ vn)) conj vars
      "swap_pair" -> do
        let target = getRef "target"
            aIdx = getVar "var_a"
            bIdx = getVar "var_b"
        fAT <- bddRestrict b aIdx True target
        fAF <- bddRestrict b aIdx False target
        fTT <- bddRestrict b bIdx True fAT
        fTF <- bddRestrict b bIdx False fAT
        fFT <- bddRestrict b bIdx True fAF
        fFF <- bddRestrict b bIdx False fAF
        aNode <- mkNode b aIdx 0 1
        bNode <- mkNode b bIdx 0 1
        hi <- bddIte b bNode fTT fFT
        lo <- bddIte b bNode fTF fFF
        bddIte b aNode hi lo
      _ -> error ("op: " ++ op)
    return (acc ++ [(name, root)], Map.insert name root env)
   ) ([], initialEnv) operationsArr

  writeExtended b formulaRoots opRoots

  let allRoots = formulaRoots ++ opRoots
  writeQueries b numVars varOrder varIdx allRoots queriesArr

  putStrLn "BDD engine completed"
HASKELL_EOF

ghc -O2 -o /opt/bdd-engine/bin/bdd-engine /opt/bdd-engine/src/Main.hs 2>&1 | tail -20

/opt/bdd-engine/bin/bdd-engine

ls -la /var/lib/bdd-engine/
echo "solve.sh completed"
