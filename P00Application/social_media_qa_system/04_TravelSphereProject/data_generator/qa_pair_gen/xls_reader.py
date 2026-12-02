import openpyxl


class XlsReader:
    def __init__(self):
        self.file_name = None
        self.workbook = None
        self.sheet = None
        self.headers = None
        self.current_row = 2  # Assuming first row is header

    def open(self, file_name):
        self.file_name = file_name
        self.workbook = openpyxl.load_workbook(file_name, read_only=True)
        self.sheet = self.workbook.active

    def read_head(self):
        self.headers = []
        for cell in next(self.sheet.iter_rows(min_row=1, max_row=1, values_only=True)):
            self.headers.append(cell)

        # Check for null values in between non-null values
        for i in range(1, len(self.headers) - 1):
            if self.headers[i] is None and self.headers[i - 1] is not None and self.headers[i + 1] is not None:
                raise ValueError("Header has a null value between two non-null values.")

        self.current_row = 2
        return self.readcol(is_head=True)

    def readcol(self, is_head=False):
        row_data = next(self.sheet.iter_rows(min_row=self.current_row, max_row=self.current_row, values_only=True))
        if is_head:
            return {self.headers[i]: row_data[i] for i in range(len(self.headers))}

        if self.headers:
            row_dict = {}
            for i, header in enumerate(self.headers):
                row_dict[header] = row_data[i] if i < len(row_data) else None
            # If there are extra columns in the row that are not in the header
            if len(row_data) > len(self.headers):
                extra_columns = row_data[len(self.headers):]
                row_dict['extra_columns'] = extra_columns
            self.current_row += 1
            return row_dict
        else:
            self.current_row += 1
            return list(row_data)

    def close(self):
        self.workbook.close()
        self.file_name = None
        self.workbook = None
        self.sheet = None
        self.headers = None
        self.current_row = 2

# Example usage:
# reader = XlsReader()
# reader.open("example.xlsx")
# headers = reader.read_head()
# print(headers)
# while True:
#     try:
#         row = reader.readcol()
#         print(row)
#     except StopIteration:
#         break
# reader.close()
