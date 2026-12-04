Attribute VB_Name = "FundFields"
Option Explicit

' Run on the generated WORKING COPY only, after importing this module into a
' trusted Word template and loading matching source tags into this document.
' Third-party citation-manager fields are deliberately not modified.
Public Sub FundApplyFields()
    Dim doc As Document, figures As Collection, cites As Collection
    Dim fields As Collection, marks As Collection, k As Variant, src As Source
    Dim i As Long, text As String, tok As String, start As Long, finish As Long
    Dim f As Field, r As Range, bm As String, known As Boolean, errors As Long
    Set doc = ActiveDocument
    Set figures = New Collection: Set cites = New Collection
    Set fields = New Collection: Set marks = New Collection
    text = doc.Content.Text
    start = InStr(1, text, "[[FUND_", vbBinaryCompare)
    Do While start > 0
        finish = InStr(start, text, "]]", vbBinaryCompare)
        If finish = 0 Then Err.Raise vbObjectError + 710, , "Unclosed FUND marker"
        tok = Mid$(text, start, finish - start + 2)
        marks.Add tok
        If Left$(tok, 11) = "[[FUND_FIG:" Then
            k = Mid$(tok, 12, Len(tok) - 13)
            If doc.Bookmarks.Exists("F_" & CStr(k)) Then Err.Raise vbObjectError + 711, , "Existing bookmark: " & CStr(k)
            On Error GoTo DuplicateFigure
            figures.Add CStr(k), CStr(k)
            On Error GoTo 0
        ElseIf Left$(tok, 13) = "[[FUND_TABLE:" Then
            k = Mid$(tok, 14, Len(tok) - 15)
            If doc.Bookmarks.Exists("F_" & CStr(k)) Then Err.Raise vbObjectError + 711, , "Existing bookmark: " & CStr(k)
            On Error GoTo DuplicateFigure
            figures.Add CStr(k), CStr(k)
            On Error GoTo 0
        ElseIf Left$(tok, 12) = "[[FUND_CITE:" Then
            k = Mid$(tok, 13, Len(tok) - 14): known = False
            For Each src In doc.Bibliography.Sources
                If src.Tag = CStr(k) Then known = True
            Next src
            If Not known Then Err.Raise vbObjectError + 712, , "Missing Word current-list source tag: " & CStr(k)
        ElseIf Left$(tok, 11) <> "[[FUND_REF:" And tok <> "[[FUND_BIB]]" Then
            Err.Raise vbObjectError + 713, , "Unknown FUND marker: " & tok
        End If
        start = InStr(finish + 2, text, "[[FUND_", vbBinaryCompare)
    Loop
    If marks.Count = 0 Then Err.Raise vbObjectError + 714, , "No FUND markers found; no changes made."
    For Each k In marks
        tok = CStr(k)
        If Left$(tok, 11) = "[[FUND_REF:" Then
            bm = Mid$(tok, 12, Len(tok) - 13): known = False
            For i = 1 To figures.Count
                If CStr(figures(i)) = bm Then known = True
            Next i
            If Not known Then Err.Raise vbObjectError + 715, , "Missing figure marker: " & bm
        End If
    Next k
    ' Create all numbered targets before resolving forward references.
    For Each k In marks
        tok = CStr(k)
        If Left$(tok, 11) = "[[FUND_FIG:" Then
            bm = "F_" & Mid$(tok, 12, Len(tok) - 13)
            Set r = MarkerRange(doc, tok)
            Set f = doc.Fields.Add(Range:=r, Type:=wdFieldEmpty, Text:="SEQ Figure \* ARABIC", PreserveFormatting:=False)
            f.Update
            doc.Bookmarks.Add Name:=bm, Range:=f.Result
            fields.Add f
        ElseIf Left$(tok, 13) = "[[FUND_TABLE:" Then
            bm = "F_" & Mid$(tok, 14, Len(tok) - 15)
            Set r = MarkerRange(doc, tok)
            Set f = doc.Fields.Add(Range:=r, Type:=wdFieldEmpty, Text:="SEQ Table \* ARABIC", PreserveFormatting:=False)
            f.Update
            doc.Bookmarks.Add Name:=bm, Range:=f.Result
            fields.Add f
        End If
    Next k
    For Each k In marks
        tok = CStr(k)
        If Left$(tok, 11) = "[[FUND_REF:" Then
            bm = "F_" & Mid$(tok, 12, Len(tok) - 13)
            Set r = MarkerRange(doc, tok)
            Set f = doc.Fields.Add(Range:=r, Type:=wdFieldEmpty, Text:="REF " & bm & " \h", PreserveFormatting:=False)
            fields.Add f
        ElseIf Left$(tok, 12) = "[[FUND_CITE:" Then
            Set r = MarkerRange(doc, tok)
            Set f = doc.Fields.Add(Range:=r, Type:=wdFieldEmpty, Text:="CITATION " & Mid$(tok, 13, Len(tok) - 14), PreserveFormatting:=False)
            fields.Add f
        ElseIf tok = "[[FUND_BIB]]" Then
            Set r = MarkerRange(doc, tok)
            Set f = doc.Fields.Add(Range:=r, Type:=wdFieldEmpty, Text:="BIBLIOGRAPHY", PreserveFormatting:=False)
            fields.Add f
        End If
    Next k
    For Each f In fields
        If Not f.Update Then errors = errors + 1
    Next f
    doc.Repaginate
    For Each f In fields
        If Not f.Update Then errors = errors + 1
    Next f
    If errors > 0 Then Err.Raise vbObjectError + 716, , "Some fields failed to update; keep this copy pending and review."
    MsgBox "Fields inserted and updated. Save the working copy as DOCX and verify citations, bookmarks and all pages in Word.", vbInformation
    Exit Sub
DuplicateFigure:
    Err.Raise vbObjectError + 717, , "Duplicate figure marker: " & CStr(k)
End Sub

Private Function MarkerRange(ByVal doc As Document, ByVal marker As String) As Range
    Dim r As Range
    Set r = doc.Content
    With r.Find
        .ClearFormatting: .Text = marker: .Forward = True: .Wrap = wdFindStop
        .MatchWildcards = False
        If Not .Execute Then Err.Raise vbObjectError + 718, , "Marker missing: " & marker
    End With
    Set MarkerRange = r
End Function
