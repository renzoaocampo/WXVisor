import wx
import pandas as pd
import matplotlib
matplotlib.use("WXAgg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_wxagg import FigureCanvasWxAgg as Canvas


OPS = ["==","!=","<",">","<=",">=","contains"]


class FilterRow(wx.Panel):
    def __init__(self,parent,columns,remove_callback):
        super().__init__(parent)

        self.remove_callback = remove_callback

        s=wx.BoxSizer(wx.HORIZONTAL)

        self.col=wx.ComboBox(self,choices=columns,style=wx.CB_READONLY)
        self.op=wx.ComboBox(self,choices=OPS,style=wx.CB_READONLY)
        self.val=wx.TextCtrl(self)
        rem=wx.Button(self,label="X")

        s.Add(self.col,1,wx.ALL,2)
        s.Add(self.op,1,wx.ALL,2)
        s.Add(self.val,1,wx.ALL,2)
        s.Add(rem,0,wx.ALL,2)

        self.SetSizer(s)

        rem.Bind(wx.EVT_BUTTON,self.remove)


    def remove(self,event):
        self.remove_callback(self)
        self.Destroy()


    def expr(self):
        if not self or not self.col:
            return None

        c=self.col.GetValue()
        o=self.op.GetValue()
        v=self.val.GetValue()

        if not c or not o or v=="":
            return None

        if o=="contains":
            return f"{c}.astype(str).str.contains('{v}')"

        if v.replace('.','',1).isdigit():
            return f"{c}{o}{v}"

        return f"{c}{o}'{v}'"
    
    def expr(self):
        c=self.col.GetValue()
        o=self.op.GetValue()
        v=self.val.GetValue()
        if not c or not o or v=="":
            return None
        if o=="contains":
            return f"{c}.astype(str).str.contains('{v}')"
        if v.replace('.','',1).isdigit():
            return f"{c}{o}{v}"
        return f"{c}{o}'{v}'"



class App(wx.Frame):
    def __init__(self):
        super().__init__(None,title="Scientific CSV Viewer",size=(1200,750))
        panel=wx.Panel(self)
        self.panel=panel

        self.df=None
        self.filters=[]

        # FILE
        load=wx.Button(panel,label="Load CSV")
        load.Bind(wx.EVT_BUTTON,self.load)

        # AXIS SELECT
        self.xSel=wx.ComboBox(panel,style=wx.CB_READONLY)
        self.ySel=wx.ComboBox(panel,style=wx.CB_READONLY)
        self.zSel=wx.ComboBox(panel,style=wx.CB_READONLY)
        self.cSel=wx.ComboBox(panel,style=wx.CB_READONLY)

        grid=wx.FlexGridSizer(4,2,5,5)
        grid.AddMany([
            (wx.StaticText(panel,label="X"),0),(self.xSel,1,wx.EXPAND),
            (wx.StaticText(panel,label="Y"),0),(self.ySel,1,wx.EXPAND),
            (wx.StaticText(panel,label="Z"),0),(self.zSel,1,wx.EXPAND),
            (wx.StaticText(panel,label="Color"),0),(self.cSel,1,wx.EXPAND),
        ])
        grid.AddGrowableCol(1,1)

        # FILTERS
        self.filterBox=wx.BoxSizer(wx.VERTICAL)
        addFilter=wx.Button(panel,label="+ Filter")
        addFilter.Bind(wx.EVT_BUTTON,self.add_filter)

        # PLOTS
        p1=wx.Button(panel,label="1D")
        p2=wx.Button(panel,label="2D")
        p3=wx.Button(panel,label="3D")

        p1.Bind(wx.EVT_BUTTON,self.plot1d)
        p2.Bind(wx.EVT_BUTTON,self.plot2d)
        p3.Bind(wx.EVT_BUTTON,self.plot3d)

        # MATPLOTLIB
        self.fig=plt.Figure()
        self.canvas=Canvas(panel,-1,self.fig)

        # resize binding
        self.Bind(wx.EVT_SIZE,self.on_resize)

        # LAYOUT
        left=wx.BoxSizer(wx.VERTICAL)
        left.Add(load,0,wx.EXPAND|wx.ALL,5)
        left.Add(wx.StaticText(panel,label="Axes"),0,wx.LEFT,5)
        left.Add(grid,0,wx.EXPAND|wx.ALL,5)
        left.Add(wx.StaticText(panel,label="Filters"),0,wx.LEFT,5)
        left.Add(addFilter,0,wx.EXPAND|wx.ALL,3)
        left.Add(self.filterBox,1,wx.EXPAND|wx.ALL,5)
        left.Add(p1,0,wx.EXPAND|wx.ALL,2)
        left.Add(p2,0,wx.EXPAND|wx.ALL,2)
        left.Add(p3,0,wx.EXPAND|wx.ALL,2)

        main=wx.BoxSizer(wx.HORIZONTAL)
        main.Add(left,0,wx.EXPAND)
        main.Add(self.canvas,1,wx.EXPAND)

        panel.SetSizer(main)
        self.Show()

    def remove_filter(self,row):
        if row in self.filters:
            self.filters.remove(row)
    # RESIZE CANVAS
    def on_resize(self,event):
        self.canvas.SetSize(self.panel.GetClientSize())
        self.canvas.draw()
        event.Skip()


    # DATA LOAD
    def load(self,e):
        dlg=wx.FileDialog(self,"Open CSV","","","CSV files (*.csv)|*.csv",wx.FD_OPEN)
        if dlg.ShowModal()==wx.ID_OK:
            self.df=pd.read_csv(dlg.GetPath())
            cols=self.df.columns.tolist()
            for box in (self.xSel,self.ySel,self.zSel,self.cSel):
                box.Set(cols)

    
    # FILTER ADD
    def add_filter(self,e):
        if self.df is None:return
        row=FilterRow(self.panel,self.df.columns.tolist(),self.remove_filter)
        self.filterBox.Add(row,0,wx.EXPAND)
        self.filters.append(row)
        self.Layout()


    # FILTER APPLY
    def filtered_df(self):
        if self.df is None:return None

        alive=[]
        q=[]

        for f in self.filters:
            if not f or not f.IsShown():
                continue
            alive.append(f)
            ex=f.expr()
            if ex:q.append(ex)

        self.filters=alive

        if not q:return self.df
        return self.df.query(" and ".join(q))


    # AX CREATOR
    def ax(self,proj=None):
        self.fig.clf()
        return self.fig.add_axes([0,0,1,1],projection=proj)


    # DENSITY MODE
    def dense_mode(self,n):
        return n>150000


    # 1D
    def plot1d(self,e):
        df=self.filtered_df()
        if df is None:return
        y=self.ySel.GetValue()
        if not y:return

        ax=self.ax()
        ax.plot(df[y])
        ax.set_title(y)
        self.canvas.draw()


    # 2D
    def plot2d(self,e):
        df=self.filtered_df()
        if df is None:return
        x,y=self.xSel.GetValue(),self.ySel.GetValue()
        if not x or not y:return
        c=self.cSel.GetValue() or None

        ax=self.ax()

        n=len(df)
        size=max(1,20000/n)

        if self.dense_mode(n):
            ax.hexbin(df[x],df[y],gridsize=200,cmap="viridis")
        else:
            sc=ax.scatter(
                df[x],df[y],
                c=df[c] if c else None,
                s=size,
                rasterized=True
            )
            if c:self.fig.colorbar(sc,ax=ax)

        ax.set_xlabel(x);ax.set_ylabel(y)
        self.canvas.draw()


    # 3D
    def plot3d(self,e):
        df=self.filtered_df()
        if df is None:return
        x,y,z=self.xSel.GetValue(),self.ySel.GetValue(),self.zSel.GetValue()
        if not x or not y or not z:return
        c=self.cSel.GetValue() or None

        ax=self.ax("3d")

        n=len(df)
        size=max(1,20000/n)

        sc=ax.scatter(
            df[x],df[y],df[z],
            c=df[c] if c else None,
            s=size,
            rasterized=True
        )

        if c:self.fig.colorbar(sc,ax=ax)

        ax.set_xlabel(x)
        ax.set_ylabel(y)
        ax.set_zlabel(z)

        self.canvas.draw()


if __name__=="__main__":
    app=wx.App(False)
    App()
    app.MainLoop()