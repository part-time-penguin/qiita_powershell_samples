
import './Table.css';

import React from "react";
import axios from "axios";


class Table extends React.Component {
    constructor(props) {
      super(props);
      this.state = {
          table : '' ,
          message:''
        };
      this.base_url = "http://localhost:8000/ms";
      this.session = '';
      this.width = 30;
      this.hight = 16;
      this.mine = 99;
      this.fields = null;
    }
   
    componentDidMount = () => {
        this.updateTable();
    }

    handleClick = () => {
        this.updateTable();
    }
    
    updateTable = () => {
        axios
            .post(this.base_url , {
                    "width": this.width,
                    "hight": this.hight,
                    "mine": this.mine,
                    "seed" : Date.now()})
            .then(res => {
                var data = res.data;
                this.get_fields(data.session);
                })
            .catch(err =>{
                console.log(err);
            });
    }

    get_fields = (session) => {   
        this.session = session;     
        const session_url = this.base_url + "/" + this.session;
        axios
            .get(session_url)
            .then(res => {
                this.showTable(res.data);
                })
            .catch(err =>{
                console.log(err);
            });
    }
    
    showTable = (fields) => {

        this.fields = fields;
        var items = []
        for(var y = 0 ; y < fields.height ; y++){
            for(var x = 0 ; x < fields.width ; x++){
                var i = y * fields.width + x;
                var c = fields.cells[i];
                var filename = '';
                if(c.open === 0)
                    if(c.flag === 1)
                        filename = `${process.env.PUBLIC_URL}/flag.png`;
                    else
                        filename = `${process.env.PUBLIC_URL}/close.png`;
                else
                    if(c.mine === 1)
                        filename = `${process.env.PUBLIC_URL}/mine.png`
                    else if(c.number)
                        filename = `${process.env.PUBLIC_URL}/` + c.number + `.png`
                    else
                        filename = `${process.env.PUBLIC_URL}/open.png`;
                items.push(<img name={i} src={filename} onClick={(e)=>{ this.choiceDiv(e) } } />);
            }
            items.push(<br/>);
        }

        this.setState({table : (<dev>{items}</dev>)});

        if(fields.status === "over") 
            alert("over");
        else if(fields.status === "cleared") 
            alert("cleared");

        var rest_label = "[Rest:" + fields.rest + "]" ;
        this.setState({message : rest_label});
    }

    choiceDiv = (e) => {
        var num = parseInt(e.currentTarget.name);
        var x = num % this.width;    
        var y = num / this.width;

        if( this.fields.status === "over" || 
            this.fields.status === "cleared") {
            return;
        }
        
        if (e.ctrlKey){
            if( this.fields.cells[num].open === 0){
                var flag = 0;
                if(this.fields.cells[num].flag === 0){
                    flag = 1
                }
                this.setFlag(x, y, flag)
            }
        }
        else{
            if( this.fields.cells[num].open === 0 && 
                this.fields.cells[num].flag === 0){
                this.openCell(x,y)
            }
        }
    }

    setFlag = (x,y,flag) => {
        const flag_url = this.base_url + "/" + this.session + "/flag";
        axios
            .post(flag_url , { "x": x, "y": y, flag: flag})
            .then(res => {
                this.showTable(res.data);
                })
            .catch(err =>{
                console.log(err);
            });
    }

    openCell = (x,y) =>{
        
        const session_url = this.base_url + "/" + this.session;
        axios
            .post(session_url , { "x": x, "y": y})
            .then(res => {
                this.showTable(res.data);
                })
            .catch(err =>{
                console.log(err);
            });
    }

    render() {
        return (
            <div>
                <button onClick={() => this.handleClick()}>[リセット]</button>
                <div>{this.state.message}</div>                
                <div className="Table-fields">{this.state.table}</div>                
            </div>
        );
    }
  }
  
  export default Table;

