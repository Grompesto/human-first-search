'use client';

import { useState } from "react";
import { Slider } from "@/components/ui/slider";
import { Button } from "@/components/ui/button";
import { Bot, Brain } from "lucide-react";

export default function SearchSettings() {
    const [strictness, setStrictness] = useState([0]);
    
    function handleValueChange(value: number[]) {
        setStrictness(value);
    }
    function handleReset() {
        setStrictness([0]);
    }
    
    return (
        <div className="
            flex flex-col gap-4 items-center 
            bg-card/95 backdrop-blur-sm 
            border border-[#82966A]/30 
            rounded-3xl 
            p-6 
            shadow-sm shadow-[#82966A]/10 
            w-full 
            transition-all duration-300
        ">
            <div className="flex items-center justify-between w-full">
                <h2 className="text-olive text-lg font-semibold">AI Strictness</h2>
                <span className="font-semibold text-primary">{strictness[0]}%</span>
            </div>
            <div className="flex items-center justify-between w-full text-sm text-foreground">
                <div className="flex items-center gap-2">
                    <Bot className="text-sage w-5 h-5 shrink-0"/>
                    <span>AI-generated</span>
                </div>
                <div className="flex items-center gap-2">
                    <span>Human-created</span>
                    <Brain className="text-sage w-5 h-5 shrink-0"/>
                </div>
            </div>
            <Slider
                value={strictness}
                onValueChange={handleValueChange}
                min={0}
                max={100}
                step={1}
                aria-label="AI Strictness"
                className="w-full py-2"
            />
            <p className="text-sm text-muted-foreground w-full text-left leading-relaxed">
                Adjust how strongly experimental AI signals influence search result ranking. At 0%, no AI penalty is applied.
            </p>
            <Button  
                type="button" 
                onClick={handleReset} 
                variant="outline"
                className="
                    self-end 
                    rounded-xl 
                    border-[#82966A]/30 
                    hover:bg-[#82966A]/10 
                    text-foreground
                ">
                Reset
            </Button>
        </div>
    );
}