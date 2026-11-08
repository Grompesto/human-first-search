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
        <div className="flex flex-col gap-4 items-center rounded-2xl border bg-card p-5 w-full">
            <div className="flex items-center justify-between w-full">
                <h2 className="text-lg font-semibold">AI Strictness</h2>
                <span className="font-semibold text-primary">{strictness[0]}%</span>
            </div>
            <div className="flex items-center justify-between w-full">
                <div className="flex items-center gap-2">
                    <Bot className="text-sage w-5 h-5 shrink-0"/>
                    <p>AI-generated</p>
                </div>
                <div className="flex items-center gap-2">
                    <p>Human-created</p>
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
                className="w-full"
            />
            <p className="text-sm text-muted-foreground w-full text-left">
            Adjust how strongly experimental AI signals influence search result ranking. At 0%, no AI penalty is applied.
            </p>
            <Button  type="button" 
            onClick={handleReset} 
            variant="outline"
            className="self-end">Reset</Button>
        </div>
    );
}