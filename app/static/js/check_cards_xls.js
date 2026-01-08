/*! xlsx.custom.min.js (C) 2023-present SheetJS -- http://sheetjs.com */
(function() {
    var XLSX = {};

    (function make_xlsx(XLSX){
        var SSF = XLSX.SSF = {};

        function make_ssf(XLSX) {
            var table_fmt = {};
            XLSX.table_fmt = table_fmt;
        }

        function make_book(XLSX) {
            XLSX.utils = {};
            XLSX.utils.book_new = function() {
                return { SheetNames: [], Sheets: {} };
            };
            XLSX.utils.book_append_sheet = function(wb, ws, name) {
                wb.SheetNames.push(name);
                wb.Sheets[name] = ws;
            };
        }

        function make_table(XLSX) {
            XLSX.utils.table_to_sheet = function(table, opts) {
                var ws = {};
                var range = {s: {c: 10000000, r: 10000000}, e: {c: 0, r: 0 }};
                var rows = table.rows;
                for (var R = 0; R < rows.length; ++R) {
                    var row = rows[R];
                    for (var C = 0; C < row.cells.length; ++C) {
                        if(range.s.r > R) range.s.r = R;
                        if(range.s.c > C) range.s.c = C;
                        if(range.e.r < R) range.e.r = R;
                        if(range.e.c < C) range.e.c = C;
                        var cell = {v: row.cells[C].innerText};
                        if (cell.v == null) continue;
                        var cell_ref = XLSX.utils.encode_cell({c:C,r:R});
                        ws[cell_ref] = cell;
                    }
                }
                ws['!ref'] = XLSX.utils.encode_range(range);
                return ws;
            };
            XLSX.utils.table_to_book = function(table, opts) {
                var wb = XLSX.utils.book_new();
                var ws = XLSX.utils.table_to_sheet(table, opts);
                XLSX.utils.book_append_sheet(wb, ws, opts.sheet || "Sheet1");
                return wb;
            };
            XLSX.utils.encode_cell = function(cell) {
                return XLSX.utils.encode_col(cell.c) + XLSX.utils.encode_row(cell.r);
            };
            XLSX.utils.encode_col = function(col) {
                return col >= 26 ? XLSX.utils.encode_col(((col / 26 | 0) - 1)) + String.fromCharCode(col % 26 + 65) : String.fromCharCode(col + 65);
            };
            XLSX.utils.encode_row = function(row) {
                return (row + 1).toString();
            };
            XLSX.utils.encode_range = function(range) {
                return XLSX.utils.encode_cell(range.s) + ":" + XLSX.utils.encode_cell(range.e);
            };
        }

        make_ssf(XLSX);
        make_book(XLSX);
        make_table(XLSX);

        XLSX.write = function(wb, opts) {
            var o = opts || {};
            var out = "";
            for (var i = 0; i < wb.SheetNames.length; ++i) {
                var name = wb.SheetNames[i];
                var ws = wb.Sheets[name];
                for (var cell in ws) {
                    if (cell[0] === "!") continue;
                    out += cell + ":" + ws[cell].v + "\n";
                }
            }
            return out;
        };

        XLSX.writeFile = function(wb, filename) {
            var wbout = XLSX.write(wb, { bookType: 'xlsx', type: 'binary' });

            function s2ab(s) {
                var buf = new ArrayBuffer(s.length);
                var view = new Uint8Array(buf);
                for (var i = 0; i < s.length; i++) view[i] = s.charCodeAt(i) & 0xFF;
                return buf;
            }

            var blob = new Blob([s2ab(wbout)], { type: "application/octet-stream" });
            var link = document.createElement("a");
            link.href = URL.createObjectURL(blob);
            link.download = filename;
            document.body.appendChild(link);
            link.click();
            document.body.removeChild(link);
        };

        window.XLSX = XLSX;
    })(XLSX);

})();
