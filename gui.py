#!/usr/bin/env python3
"""Local graphical interface for Price List Checker. No network access."""
import csv
from collections import Counter
from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading
import queue
from pricecheck import rows, cell, read_list, compare, write_csv

LABELS = {'added': ('Added', 'Добавлено'), 'removed': ('Missing from new list', 'Нет в новом прайсе'), 'price_changed': ('Price changed', 'Цена изменилась'), 'unchanged': ('Unchanged', 'Без изменений'), 'needs_review': ('Needs review', 'Требует проверки')}


def compare_files(old, new, old_sku, new_sku, old_price, new_price, output, old_sheet=None, new_sheet=None, delimiter=',', decimal_mark='.'):
    """Compare and save exclusively to a new directory; return counts."""
    old, old_issues = read_list(Path(old), old_sku, old_price, old_sheet, delimiter, decimal_mark)
    new, new_issues = read_list(Path(new), new_sku, new_price, new_sheet, delimiter, decimal_mark)
    result = list(compare(old, new)); target = Path(output)
    target.mkdir(exist_ok=False)
    write_csv(target / 'comparison.csv', ['sku','status','old_price','new_price','delta','old_rows','new_rows'], result)
    write_csv(target / 'issues.csv', ['source','sku','issue','row','value'], [(side,*p) for side, problems in [('old',old_issues),('new',new_issues)] for p in problems])
    return Counter(record[1] for record in result), len(old_issues)+len(new_issues)


def get_headers(path, sheet, delimiter):
    stream=rows(Path(path), sheet or None, delimiter)
    try:
        return [cell(value) for value in next(stream, []) if cell(value)]
    finally:
        stream.close()


def choose_default(names, options):
    lookup={x.casefold():x for x in names}
    return next((lookup[x.casefold()] for x in options if x.casefold() in lookup),'')


class PriceCheckerApp:
    def __init__(self, root):
        self.root=root; self.lang=tk.IntVar(value=1); self.files=[tk.StringVar(),tk.StringVar()]; self.sheets=[tk.StringVar(),tk.StringVar()]; self.skus=[tk.StringVar(),tk.StringVar()]; self.prices=[tk.StringVar(),tk.StringVar()]; self.delimiter=tk.StringVar(value=','); self.decimal=tk.StringVar(value='.'); self.output=tk.StringVar(value=str(Path.home()/'Documents')); self.status=tk.StringVar(); self.stats={s:tk.StringVar(value='—') for s in LABELS}; self.result=None; self.issue_count=0; self.events=queue.Queue(); self.running=False; self.trans=[]; self.combo=[]
        root.title('Price List Checker'); root.geometry('820x660'); root.minsize(730,600)
        style=ttk.Style(root); style.configure('Title.TLabel',font=('Helvetica',24,'bold')); style.configure('Total.TLabel',font=('Helvetica',18,'bold'))
        outer=ttk.Frame(root,padding=20); outer.pack(fill='both',expand=True); outer.columnconfigure(1,weight=1)
        ttk.Label(outer,text='Price List Checker',style='Title.TLabel').grid(row=0,column=0,columnspan=2,sticky='w')
        ttk.Button(outer,text='RU / EN',command=self.toggle_language).grid(row=0,column=2,sticky='e')
        self.label(outer,'Compare two Excel or CSV files on this computer. Originals stay unchanged.','Сравнивайте два Excel или CSV файла на этом компьютере. Оригиналы не меняются.',row=1,column=0,columnspan=3,sticky='w',pady=(4,12))
        for i in range(2):
            group=ttk.LabelFrame(outer,padding=10); group.grid(row=2+i,column=0,columnspan=3,sticky='ew',pady=5); group.columnconfigure(1,weight=1); self.trans.append((group,'Old price list' if i==0 else 'New price list','Старый прайс' if i==0 else 'Новый прайс'))
            self.label(group,'File','Файл',row=0,column=0,sticky='w'); ttk.Entry(group,textvariable=self.files[i],state='readonly').grid(row=0,column=1,columnspan=3,sticky='ew',padx=6); self.button(group,'Choose…','Выбрать…',lambda i=i:self.select_file(i),row=0,column=4)
            self.label(group,'Sheet','Лист',row=1,column=0,sticky='w',pady=4); sheet=ttk.Combobox(group,textvariable=self.sheets[i],state='readonly',width=12); sheet.grid(row=1,column=1,sticky='ew',padx=6); sheet.bind('<<ComboboxSelected>>',lambda _,i=i:self.refresh_headers(i))
            self.label(group,'SKU','Артикул',row=2,column=0,sticky='w'); sku=ttk.Combobox(group,textvariable=self.skus[i],state='readonly'); sku.grid(row=2,column=1,sticky='ew',padx=6); self.label(group,'Price','Цена',row=2,column=2,sticky='e'); pr=ttk.Combobox(group,textvariable=self.prices[i],state='readonly',width=14); pr.grid(row=2,column=3,columnspan=2,sticky='ew',padx=6); self.combo.append((sheet,sku,pr))
        opts=ttk.Frame(outer); opts.grid(row=4,column=0,columnspan=3,sticky='ew',pady=8)
        self.label(opts,'CSV delimiter','Разделитель CSV',row=0,column=0); d=ttk.Combobox(opts,textvariable=self.delimiter,values=[',',';','TAB'],state='readonly',width=5); d.grid(row=0,column=1,padx=6); d.bind('<<ComboboxSelected>>',lambda _: self.reload_csv())
        self.label(opts,'Decimal mark','Десятичный знак',row=0,column=2,padx=(15,0)); ttk.Combobox(opts,textvariable=self.decimal,values=['.',','],state='readonly',width=5).grid(row=0,column=3,padx=6)
        self.label(outer,'Save reports to','Папка для отчётов',row=5,column=0,sticky='w'); ttk.Entry(outer,textvariable=self.output,state='readonly').grid(row=5,column=1,sticky='ew',padx=8); self.button(outer,'Choose…','Выбрать…',self.select_output,row=5,column=2)
        self.run_button=self.button(outer,'Compare and save','Сравнить и сохранить',self.start,row=6,column=0,columnspan=3,sticky='ew',pady=12)
        results=ttk.Frame(outer); results.grid(row=7,column=0,columnspan=3,sticky='ew');
        for j,(key,(en,ru)) in enumerate(LABELS.items()):
            results.columnconfigure(j,weight=1); ttk.Label(results,textvariable=self.stats[key],style='Total.TLabel').grid(row=0,column=j,padx=5); self.label(results,en,ru,row=1,column=j,padx=5)
        ttk.Label(outer,textvariable=self.status,wraplength=740,foreground='#425466').grid(row=8,column=0,columnspan=3,sticky='w',pady=12)
        self.translate(); self.status.set(self.text('Select two files to start.','Выберите два файла для начала.')); root.after(100,self.poll)

    def text(self,en,ru): return (en,ru)[self.lang.get()]
    def label(self,parent,en,ru,**grid):
        o=ttk.Label(parent); o.grid(**grid); self.trans.append((o,en,ru)); return o
    def button(self,parent,en,ru,command,**grid):
        o=ttk.Button(parent,command=command); o.grid(**grid); self.trans.append((o,en,ru)); return o
    def translate(self):
        for o,en,ru in self.trans:o.configure(text=self.text(en,ru))
    def toggle_language(self):
        self.lang.set(1-self.lang.get()); self.translate()
        if self.result:self.show_result(*self.result)
    def delim(self):return '\t' if self.delimiter.get()=='TAB' else self.delimiter.get()
    def select_file(self,i):
        f=filedialog.askopenfilename(filetypes=[('Excel / CSV','*.xlsx *.csv'),('Excel','*.xlsx'),('CSV','*.csv')]);
        if not f:return
        self.load_file(i,f)
    def load_file(self,i,f):
        try:
            self.files[i].set(f); self.sheets[i].set(''); sheet,_,_=self.combo[i]
            if Path(f).suffix.lower()=='.xlsx':
                from openpyxl import load_workbook
                book=load_workbook(f,read_only=True,data_only=True)
                try: names=book.sheetnames
                finally: book.close()
                sheet.configure(values=names,state='readonly');self.sheets[i].set(names[0])
            else:sheet.configure(values=[],state='disabled')
            self.refresh_headers(i)
        except Exception as error:
            self.files[i].set(''); self.sheets[i].set(''); self.skus[i].set(''); self.prices[i].set(''); messagebox.showerror('Price List Checker',str(error))
    def refresh_headers(self,i):
        if not self.files[i].get():return
        try:
            names=get_headers(self.files[i].get(),self.sheets[i].get(),self.delim()); _,sku,pr=self.combo[i]; sku.configure(values=names);pr.configure(values=names); self.skus[i].set(choose_default(names,['SKU','Article','Артикул','Код','Код товара']));self.prices[i].set(choose_default(names,['Price','Цена','Цена продажи','Cost','Стоимость']))
        except Exception as error:
            self.skus[i].set('');self.prices[i].set(''); messagebox.showerror('Price List Checker',str(error))
    def reload_csv(self):
        for i in range(2):
            if self.files[i].get().lower().endswith('.csv'):self.refresh_headers(i)
    def select_output(self):
        selection=filedialog.askdirectory(initialdir=self.output.get());
        if selection:self.output.set(selection)
    def start(self):
        if self.running:return
        values=[v.get() for v in self.files+self.skus+self.prices]
        if not all(values) or any(self.skus[i].get()==self.prices[i].get() for i in range(2)):
            messagebox.showwarning('Price List Checker',self.text('Select two files and distinct SKU and price columns.','Выберите два файла и разные столбцы артикула и цены.'));return
        destination=Path(self.output.get())/('pricecheck-report-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
        args=(self.files[0].get(),self.files[1].get(),self.skus[0].get(),self.skus[1].get(),self.prices[0].get(),self.prices[1].get(),destination,self.sheets[0].get() or None,self.sheets[1].get() or None,self.delim(),self.decimal.get())
        self.running=True;self.run_button.configure(state='disabled');self.status.set(self.text('Comparing…','Сверяю…'));self.result=None
        for value in self.stats.values():value.set('—')
        def work():
            try:self.events.put(('ok',compare_files(*args),destination))
            except Exception as e:self.events.put(('error',str(e)))
        threading.Thread(target=work,daemon=True).start()
    def poll(self):
        try: event=self.events.get_nowait()
        except queue.Empty:event=None
        if event:
            self.running=False;self.run_button.configure(state='normal')
            if event[0]=='ok': self.result=(event[1][0],event[1][1],event[2]);self.show_result(*self.result)
            else:self.status.set(self.text('Comparison failed: ','Ошибка сверки: ')+event[1])
        self.root.after(100,self.poll)
    def show_result(self,counts,issues,path):
        for key,value in self.stats.items():value.set(str(counts.get(key,0)))
        self.status.set(self.text(f'Total: {sum(counts.values()):,} SKUs. Input issues: {issues}. Reports: {path}',f'Всего: {sum(counts.values()):,} артикулов. Ошибок входных данных: {issues}. Отчёты: {path}'))

if __name__=='__main__':
    root=tk.Tk(); app=PriceCheckerApp(root); root.mainloop()
